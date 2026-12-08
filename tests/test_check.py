"""Regression tests for scripts/check.py using a local http.server mock site.

Run: python3 -m unittest discover -s tests
"""
import os
import sys
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import check  # noqa: E402

KO_PAGE = """<!doctype html>
<html class='x' lang='ko'><head>
<meta charset='euc-kr'>
<title>테스트 회사 | 한국어 본문</title>
<meta content='한국 중소기업을 위한 AI 검색 노출 점검 서비스를 소개하는 설명 문장입니다' name='description'>
<meta content='테스트 회사' property='og:title'>
<script type='application/ld+json'>{"@context":"https://schema.org","@graph":[{"@type":"Organization","name":"테스트"}]}</script>
</head><body><h1 class='hero'>안녕하세요</h1></body></html>"""

HTML_404 = b"<!doctype html><html><body>Not Found</body></html>"


@contextmanager
def serve(routes):
    """routes: {path: (status, content_type, bytes)} or callable(handler)->tuple."""
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            r = routes.get(self.path, (404, "text/html", HTML_404))
            if callable(r):
                r = r(self)
            status, ctype, body = r
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}/"
    finally:
        srv.shutdown()
        srv.server_close()


def run(url, **kw):
    return {n: (s, e) for n, s, e in check.check(url, allow_private=True, **kw)}


class CheckTests(unittest.TestCase):
    def test_single_quotes_euckr_single_language(self):
        routes = {
            # charset only in <meta>, not in the header → must fall back correctly
            "/": (200, "text/html", KO_PAGE.encode("euc-kr")),
            "/llms.txt": (200, "text/html; charset=utf-8", b"<!doctype html><html>spa</html>"),
            "/robots.txt": (200, "text/plain",
                            b"User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
                            b"Sitemap: http://x/sitemap.xml\n"),
        }
        with serve(routes) as url:
            r = run(url)
        self.assertEqual(r["title"], ("통과", "테스트 회사 | 한국어 본문"))
        self.assertEqual(r["meta description"][0], "통과")
        self.assertEqual(r["html lang"], ("통과", "ko"))
        self.assertEqual(r["hreflang"][0], "해당 없음")
        self.assertEqual(r["h1"], ("통과", "h1 1개"))
        self.assertIn("Organization", r["JSON-LD"][1])
        self.assertEqual(r["og 태그"], ("미흡", "빠짐: og:description"))
        self.assertEqual(r["llms.txt"][0], "없음")  # HTML fallback page is not llms.txt
        self.assertEqual(r["robots.txt"][0], "미흡")
        self.assertIn("GPTBot 차단", r["robots.txt"][1])
        self.assertIn("ClaudeBot 명시 없음", r["robots.txt"][1])
        self.assertEqual(r["sitemap 명시"][0], "통과")

    def test_robots_star_disallow_and_404_llms(self):
        routes = {
            "/": (200, "text/html; charset=utf-8",
                  b'<html lang="en"><link hreflang="en" href="/"><link hreflang="ko" href="/ko/">'),
            "/robots.txt": (200, "text/plain",
                            b"User-agent: ClaudeBot\nAllow: /\n\nUser-agent: *\nDisallow: /\n"),
        }
        with serve(routes) as url:
            r = run(url)
        self.assertEqual(r["hreflang"], ("통과", "en,ko"))
        self.assertEqual(r["llms.txt"], ("없음", "응답 404, 0자"))
        self.assertIn("ClaudeBot 허용", r["robots.txt"][1])
        self.assertIn("전체(*)", r["robots.txt"][1])
        self.assertIn("GPTBot", r["robots.txt"][1].split("차단됨:")[1])
        self.assertNotIn("ClaudeBot", r["robots.txt"][1].split("차단됨:")[1])

    def test_403_retries_with_browser_ua_unless_disabled(self):
        def page(h):
            ok = "Mozilla" in h.headers.get("User-Agent", "")
            return (200, "text/html", b"<title>ok</title>") if ok else (403, "text/html", b"no")
        with serve({"/": page}) as url:
            self.assertEqual(run(url)["접속"][0], "통과")
            self.assertEqual(run(url, browser_ua=False)["접속"][0], "확인 못 함")

    def test_rejects_bad_scheme_and_private_hosts(self):
        r = check.check("file:///etc/passwd")
        self.assertEqual(r[0][1], "확인 못 함")
        with serve({}) as url:
            r = check.check(url)  # allow_private defaults to False
        self.assertEqual(r[0][1], "확인 못 함")
        self.assertIn("내부 주소", r[0][2])

    def test_pretty_separates_manual_items_and_real_newlines(self):
        results = [("title", "없음", ""), ("llms.txt", "없음", "응답 404"),
                   ("hreflang", "해당 없음", ""), ("AI 고지(첫 화면)", "확인 못 함", "")]
        out = check.pretty("https://example.co.kr", results)
        fix, manual = out.split("👀")
        self.assertNotIn("AI 고지", fix.split("🛠")[1])
        self.assertNotIn("hreflang", fix.split("🛠")[1])
        self.assertIn("AI 고지", manual)
        self.assertNotIn("\\n", out)
        self.assertNotIn("우선순위순", out)
        self.assertIn("   > 한 줄 소개", out)

    def test_decode_cp949_fallback(self):
        self.assertEqual(check.decode("한글".encode("cp949")), "한글")


if __name__ == "__main__":
    unittest.main()
