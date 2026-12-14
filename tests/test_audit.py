from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import sys
import threading
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit import parse, crawl, normalized


class Handler(BaseHTTPRequestHandler):
    requests=[]
    def log_message(self,*args):pass
    def do_GET(self):
        self.requests.append(self.path)
        if self.path=="/redirect":
            self.send_response(302);self.send_header("Location","/folder/");self.end_headers();return
        if self.path=="/outside":
            self.send_response(302);self.send_header("Location","http://example.invalid/");self.end_headers();return
        pages={
            "/":'<html lang="en"><title>Demo</title><meta name="viewport" content="width=device-width"><h1>Start</h1><a href="/missing">Missing</a><a href="/logout">No</a><a href="/?key=private">No</a><a href="https://example.invalid">External</a><a href="/redirect">Folder</a>',
            "/folder/":'<html lang="en"><title>Folder</title><h1>Folder</h1><a href="child">Child</a>',
            "/folder/child":'<html lang="en"><title>Child</title><h1>Child</h1>',
        }
        if self.path not in pages:self.send_response(404);self.end_headers();return
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(pages[self.path].encode())


class AuditTests(unittest.TestCase):
    def test_labels_alt_and_untrusted_attributes(self):
        doc=parse('<html lang><title></title><img src="x"><label for="name">Name</label><input id="name"><input id="other"><input hidden type="hidden"><label><input></label>')
        self.assertEqual(sum("no detected label" in f["message"] for f in doc.findings),1)
        self.assertTrue(any("missing alt" in f["message"] for f in doc.findings))
        self.assertTrue(any("Missing html lang" in f["message"] for f in doc.findings))

    def test_local_crawl_is_bounded_and_skips_actions_queries_and_external(self):
        Handler.requests=[]
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            base=f"http://127.0.0.1:{server.server_port}"
            result=crawl(base+"/",6)
            self.assertTrue(any(p["status"]==404 for p in result["pages"]))
            self.assertIn("/folder/child",Handler.requests)
            self.assertNotIn("/logout",Handler.requests)
            self.assertFalse(any("key=" in p for p in Handler.requests))
            short=crawl(base+"/",1)
            self.assertEqual(len(short["pages"]),1)
            self.assertGreater(short["unvisited_due_to_limit"],0)
            blocked=crawl(base+"/outside",1)
            self.assertEqual(blocked["pages"][0]["findings"][0]["severity"],"error")
        finally:
            server.shutdown();server.server_close()

    def test_credentials_and_queries_are_rejected(self):
        for url in ("file:///a.html","http://user:secret@example.com/","https://example.com/?token=x"):
            with self.assertRaises(ValueError):normalized(url)

if __name__=="__main__":
    unittest.main()

