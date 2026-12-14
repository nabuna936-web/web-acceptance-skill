---
name: web-acceptance-skill
description: 对指定网页进行有边界的 HTTP 与 HTML 上线检查，生成断链、标签和基础结构报告，并配套真实浏览器验收清单；适用于上线前体检，不声称通过业务流程、视觉或完整无障碍审计。
---

# 网页上线体检

把自动静态检查与实际浏览器观察分开记录。脚本只获取 HTML，不提交表单、不执行 JavaScript，也不登录网站。

## 基础检查

以本 Skill 目录为基准，使用 Python 3.11+。

~~~text
python scripts/audit.py --url https://example.com/ --max-pages 6 --output new-audit
python scripts/audit.py --html local-page.html --output new-offline-audit
~~~

优先按用户提供的明确入口检查。HTTP 模式最多 20 个同源 URL，每请求超时 8 秒、HTML 上限 2 MiB。重定向在发送下一次请求前校验同源与路径。带用户密码或查询参数的 URL 不纳入扫描，动作样式的退出、删除、支付等链接排除，不爬外部站点。

用户已经提供网站检查授权时按范围执行，不额外要求拥有网站或证明身份。需要身份验证时，按现有可用浏览器工具的流程处理，并保持脚本无凭据设计。

HTML 模式只分析本地 UTF-8 HTML，不访问其中链接。默认新输出路径，不覆盖以前报告。

## 如何解释结果

- HTTP 4xx/5xx 或连接失败属于需处理的访问问题。
- 缺失 title、lang、img alt 和表单标签是静态检测线索，报告位置和原理，重要项在真实浏览器中复核。
- h1 数量和 viewport 缺失是人工复核项，不机械地判定网站不能上线。
- aria-labelledby 需要浏览器确认引用目标和实际可访问名称，脚本不会仅凭属性存在就宣称无障碍通过。
- HTTP 200、静态零发现都不能证明业务流程、手机适配、键盘可用或 WCAG 合规。
- 仅纳入链接中的资源，未爬全站。清楚说明被页数限制、排除的 URL 类型以及非 HTML 资源的检查边界。

输出 index.html、report.json、BROWSER-CHECKLIST.md。HTML 是本地可搜索报告，JSON 记录静态证据；浏览器清单初始全部未执行。

## 浏览器验证

用户需要交互验收、移动端或截图时，读取 [浏览器验收说明](references/browser-checks.md)，使用当前环境实际提供的浏览器工具补充观察。不能因为没有浏览器工具就伪造截图或操作结果。

发现问题后按影响排序，提供能复现的入口、步骤、观察和预期。修复代码在用户授权范围内进行，修复后只复核受影响项及适当回归。

测试命令为 python -m unittest discover -s tests -v。测试网络仅使用临时本机 HTTP 服务，不请求外部网站。

