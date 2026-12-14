"""Bounded read-only HTML audit. Does not execute JavaScript or submit forms."""
import argparse
from collections import deque
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from report_view import render

MAX_BODY = 2 * 1024 * 1024
ACTION = re.compile(r"(?:^|[/_.-])(logout|signout|delete|remove|unsubscribe|checkout|purchase|pay|reset|destroy)(?:$|[/_.-])", re.I)


def origin(url):
    parts = urlsplit(url)
    return (parts.scheme.lower(), (parts.hostname or "").lower(),
            parts.port or (443 if parts.scheme.lower() == "https" else 80))


def normalized(url):
    p = urlsplit(url)
    if p.scheme not in {"http", "https"} or not p.hostname or p.username or p.password:
        raise ValueError("Only HTTP(S) URLs without embedded credentials are accepted.")
    if p.query:
        raise ValueError("Query-string URLs are excluded from this static audit.")
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path or "/", "", ""))


class SameOriginRedirect(HTTPRedirectHandler):
    def __init__(self, permitted):
        self.permitted = permitted

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Check every redirect before the next request, including its action path.
        target = normalized(urljoin(req.full_url, newurl))
        if origin(target) != self.permitted or ACTION.search(urlsplit(target).path):
            raise ValueError("Cross-origin or action redirect blocked.")
        return super().redirect_request(req, fp, code, msg, headers, target)


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.findings = []
        self.labels = set()
        self.controls = []
        self.label_depth = 0
        self.headings = 0
        self.language = ""
        self.viewport = False
        self.title = ""
        self.in_title = False

    def problem(self, severity, message):
        self.findings.append({"severity": severity, "line": self.getpos()[0], "message": message})

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.language = (a.get("lang") or "").strip()
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.headings += 1
        if tag == "meta" and (a.get("name") or "").lower() == "viewport":
            self.viewport = bool((a.get("content") or "").strip())
        if tag == "label":
            self.label_depth += 1
            if a.get("for"):
                self.labels.add(a["for"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img" and "alt" not in a:
            self.problem("review", "Image missing alt attribute. Decorative images can use alt=\"\".")
        if tag in {"input", "select", "textarea"} and (a.get("type") or "").lower() not in {"hidden", "submit", "button", "image", "reset"}:
            named = bool((a.get("aria-label") or "").strip() or (a.get("title") or "").strip()
                         or self.label_depth > 0)
            if a.get("aria-labelledby"):
                # ID existence alone does not prove that referenced elements contain useful text.
                self.problem("manual", "Verify aria-labelledby references and accessible name in a browser.")
                named = True
            self.controls.append((a.get("id"), named, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in {"img", "input", "meta", "link", "br", "hr"}:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "label":
            self.label_depth = max(0, self.label_depth-1)

    def handle_data(self, data):
        if self.in_title:
            self.title += data

    def finish(self):
        if not self.title.strip():
            self.findings.append({"severity": "review", "line": 0, "message": "Missing or empty document title."})
        if not self.language:
            self.findings.append({"severity": "review", "line": 0, "message": "Missing html lang attribute."})
        if not self.viewport:
            self.findings.append({"severity": "review", "line": 0, "message": "No viewport declaration. Check mobile layout in a real browser."})
        if self.headings != 1:
            self.findings.append({"severity": "manual", "line": 0, "message": f"Found {self.headings} h1 headings. Review page structure."})
        for control_id, named, line in self.controls:
            if not named and control_id not in self.labels:
                self.findings.append({"severity": "review", "line": line, "message": "Form control has no detected label. Browser verification needed."})
        return self


def parse(text):
    document = Document()
    document.feed(text)
    document.close()
    return document.finish()


def fetch(url, permitted):
    request = Request(url, headers={"User-Agent": "web-acceptance-skill/0.1 (read-only; max 20 URLs)"})
    opener = build_opener(SameOriginRedirect(permitted))
    with opener.open(request, timeout=8) as response:
        content_type = response.headers.get_content_type()
        if content_type not in {"text/html", "application/xhtml+xml"}:
            return response.status, None, "Non-HTML resource, HTTP checked only.", response.url
        data = response.read(MAX_BODY + 1)
        if len(data) > MAX_BODY:
            raise ValueError("HTML exceeds 2 MiB.")
        encoding = response.headers.get_content_charset() or "utf-8"
        try:
            return response.status, data.decode(encoding), "", response.url
        except (UnicodeDecodeError, LookupError):
            return response.status, None, "Encoding could not be decoded. No replacement or content analysis performed.", response.url


def crawl(start, max_pages=6):
    start = normalized(start)
    if ACTION.search(urlsplit(start).path):
        raise ValueError("Action-like start URL rejected.")
    permitted = origin(start)
    queue = deque([start])
    visited = set()
    queued = {start}
    pages, skipped = [], []
    while queue and len(visited) < max_pages:
        url = queue.popleft()
        visited.add(url)
        page = {"url": url, "status": None, "title": "", "findings": []}
        try:
            status, text, note, resolved_url = fetch(url, permitted)
            page["status"] = status
            if text is not None:
                doc = parse(text)
                page["title"] = doc.title.strip()
                page["findings"] = doc.findings
                for link in doc.links:
                    try:
                        target = normalized(urljoin(resolved_url, link))
                    except ValueError:
                        continue
                    if origin(target) != permitted or ACTION.search(urlsplit(target).path):
                        # Do not export query strings, userinfo or page text in skipped entries.
                        continue
                    if target not in queued:
                        if len(queued) < max_pages:
                            queued.add(target)
                            queue.append(target)
                        else:
                            skipped.append(target)
            elif note:
                page["findings"].append({"severity": "manual", "line": 0, "message": note})
        except HTTPError as exc:
            page["status"] = exc.code
            page["findings"].append({"severity": "error", "line": 0, "message": f"HTTP {exc.code}"})
        except (URLError, ValueError, TimeoutError, OSError) as exc:
            page["findings"].append({"severity": "error", "line": 0, "message": type(exc).__name__ + ": request failed or excluded."})
        pages.append(page)
    return {"schema_version": 1, "mode": "http", "start": start, "pages": pages,
            "unvisited_due_to_limit": len(set(skipped)-visited), "max_pages": max_pages,
            "limits": ["GET only; no credentials, forms, JavaScript, external-origin links or query URLs.",
                       "HTTP 200 does not prove business flows or accessibility conformance.",
                       "No keyboard, visual, JavaScript or business-flow tests were executed."]}


def offline(path):
    if Path(path).stat().st_size > MAX_BODY:
        raise ValueError("HTML exceeds 2 MiB.")
    text = Path(path).read_text(encoding="utf-8-sig")
    doc = parse(text)
    return {"schema_version": 1, "mode": "offline",
            "pages": [{"url": Path(path).name, "status": None, "title": doc.title.strip(), "findings": doc.findings}],
            "limits": ["Offline HTML only. Links and business flows were not requested or executed."]}


def write_report(report, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    findings = [(p, f) for p in report["pages"] for f in p["findings"]]
    rows = [[p["url"], p["status"] or "not fetched", "line "+str(f["line"]), f["severity"], f["message"]]
            for p, f in findings]
    if not rows:
        rows = [["本次静态检查", "未发现已实现规则的问题", "", "manual", "仍需真实浏览器验收业务流程。"]]
    (output/"index.html").write_text(render("网页上线体检报告",
        [("已检查页面", len(report["pages"])), ("发现与待复核", len(findings)), ("业务流程验收", "未执行")],
        ["页面", "HTTP", "位置", "级别", "说明"], rows, " · ".join(report["limits"])), encoding="utf-8")
    checklist = "# 真实浏览器验收\n\n本清单未由静态检查执行。\n\n" + "\n".join(
        "- [ ] "+s for s in ["手机宽度下页面无横向溢出", "键盘可到达主要操作并看见焦点",
                            "表单有错误提示和正常成功状态", "空数据、加载、错误状态可理解",
                            "核心业务流程能完成", "新标签、下载与返回行为符合预期",
                            "提交、支付、删除等有副作用的操作先明确测试范围"])
    (output/"BROWSER-CHECKLIST.md").write_text(checklist+"\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--url")
    choice.add_argument("--html", type=Path)
    p.add_argument("--max-pages", type=int, default=6)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.max_pages <= 20:
        p.error("--max-pages must be between 1 and 20.")
    if a.output.exists():
        p.error("Output already exists. Choose a new directory.")
    try:
        report = offline(a.html) if a.html else crawl(a.url, a.max_pages)
        write_report(report, a.output)
    except (OSError, ValueError, UnicodeError) as exc:
        p.exit(2, f"Cannot audit: {exc}\n")
    count = sum(len(p["findings"]) for p in report["pages"])
    print(f"Created {a.output}. Findings/manual checks: {count}. Business flows untested.")
    return 1 if any(f["severity"]=="error" for page in report["pages"] for f in page["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())

