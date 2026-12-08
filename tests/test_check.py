"""Regression tests for scripts/check.py using a local http.server mock site.

Run: python3 -m unittest discover -s tests
"""
import io
import json
import os
import sys
import tempfile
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
    """routes: {path: (status, content_type, bytes[, headers])} or callable(handler)->tuple."""
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            r = routes.get(self.path, (404, "text/html", HTML_404))
            if callable(r):
                r = r(self)
            status, ctype, body = r[:3]
            self.send_response(status)
            for k, v in (r[3] if len(r) > 3 else {}).items():
                self.send_header(k, v)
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


LONG_BODY = "<p>" + "본문 문장입니다. " * 40 + "</p>"


class V03Tests(unittest.TestCase):
    # 3. 색인 차단·canonical
    def test_noindex_meta_and_header_are_policy_items(self):
        page = ("<html><head><meta name='robots' content='noindex,follow'>"
                "<link rel='canonical' href='/other'></head><body>" + LONG_BODY + "</body></html>")
        routes = {"/": (200, "text/html", page.encode(), {"X-Robots-Tag": "noindex"})}
        with serve(routes) as url:
            r = run(url)
            out = check.pretty(url, check.check(url, allow_private=True))
        self.assertEqual(r["색인 허용"][0], "정책 확인 필요")
        self.assertIn("meta robots", r["색인 허용"][1])
        self.assertIn("X-Robots-Tag", r["색인 허용"][1])
        self.assertEqual(r["canonical"][0], "정책 확인 필요")
        self.assertIn("/other", r["canonical"][1])
        self.assertNotIn("색인 허용", out.split("🛠")[-1].split("👀")[0])  # not in the fix list
        self.assertIn("색인 허용", out.split("👀")[1])

    def test_canonical_self_and_missing(self):
        with serve({"/": (200, "text/html", b"<link rel='canonical' href='/'>")}) as url:
            r = run(url)
        self.assertEqual(r["canonical"][0], "통과")
        self.assertEqual(r["색인 허용"][0], "통과")
        with serve({"/": (200, "text/html", b"<title>x</title>")}) as url:
            self.assertEqual(run(url)["canonical"][0], "없음")

    def test_www_pair_same_and_split(self):
        self.assertEqual(check.www_variant("https://example.co.kr/a?b=1"), "https://www.example.co.kr/a?b=1")
        self.assertEqual(check.www_variant("https://www.example.co.kr"), "https://example.co.kr/")
        self.assertIsNone(check.www_variant("http://127.0.0.1:8000/"))
        page = (200, "text/html", b"<title>x</title>")
        orig = check.www_variant
        try:
            with serve({"/": page}) as home:
                with serve({"/": lambda h: (301, "text/html", b"", {"Location": home})}) as alias:
                    check.www_variant = lambda u: alias
                    same = run(home)["대표 주소(www)"]
                with serve({"/": page}) as other:
                    check.www_variant = lambda u: other
                    split = run(home)["대표 주소(www)"]
        finally:
            check.www_variant = orig
        self.assertEqual(same[0], "통과")
        self.assertEqual(split[0], "정책 확인 필요")

    def test_www_alt_private_host_is_refused(self):
        orig = check.www_variant
        check.www_variant = lambda u: "http://127.0.0.1:9/"
        try:
            r = check.host_check("https://example.com", "https://example.com", None, False)
        finally:
            check.www_variant = orig
        self.assertEqual(r[1], "확인 못 함")
        self.assertIn("내부 주소", r[2])

    # 4. 빈 HTML
    def test_empty_html_shell_is_render_check(self):
        shell = (b"<html><head><title>App</title><style>body{}</style></head><body>"
                 b"<div id='root'></div><noscript>Enable JavaScript to run this app.</noscript>"
                 b"<script>" + b"var x=1;" * 100 + b"</script></body></html>")
        with serve({"/": (200, "text/html", shell)}) as url:
            r = run(url)
        self.assertEqual(r["본문 텍스트(서버 HTML)"][0], "렌더링 확인 필요")
        self.assertIn("0자", r["본문 텍스트(서버 HTML)"][1])
        with serve({"/": (200, "text/html", ("<head><title>t</title><body>" + LONG_BODY).encode())}) as url:
            self.assertEqual(run(url)["본문 텍스트(서버 HTML)"][0], "통과")  # unclosed <head>

    # 1. JSON·비교
    def test_json_has_ids_and_no_page_source(self):
        results = [("title", "통과", "회사"), ("llms.txt", "없음", "응답 404")]
        doc = check.to_json("https://example.co.kr/p?token=secret#x", results)
        self.assertEqual(doc["url"], "https://example.co.kr/p")
        self.assertEqual([r["id"] for r in doc["results"]], ["title", "llms_txt"])
        self.assertEqual(set(doc["results"][0]), {"id", "name", "state", "evidence"})
        self.assertNotIn("secret", json.dumps(doc))

    def test_compare_classifies_changes(self):
        old = check.to_json("https://e.kr", [("title", "없음", ""), ("h1", "통과", ""),
                                             ("llms.txt", "없음", ""), ("색인 허용", "통과", ""),
                                             ("og 태그", "미흡", "")])
        new = check.to_json("https://e.kr", [("title", "통과", ""), ("h1", "미흡", ""),
                                             ("llms.txt", "없음", ""), ("색인 허용", "정책 확인 필요", ""),
                                             ("canonical", "없음", "")])
        kinds = {rid: k for k, rid, *_ in check.compare(old, new)}
        self.assertEqual(kinds, {"title": "고쳐짐", "h1": "나빠짐", "llms_txt": "그대로",
                                 "indexable": "바뀜(판단 보류)", "canonical": "새 항목", "og": "이번엔 없음"})
        self.assertIn("고쳐짐: title 없음 → 통과", check.pretty_compare(old, check.compare(old, new)))

    def test_main_save_then_compare(self):
        seq = [[("title", "없음", "")], [("title", "통과", "회사")]]
        orig = check.check
        check.check = lambda *a, **k: seq.pop(0)
        try:
            with tempfile.TemporaryDirectory() as d:
                f = os.path.join(d, "before.json")
                with redirect_out() as _:
                    check.main(["--save", f, "https://e.kr"])
                with redirect_out() as out:
                    check.main(["--json", "--compare", f, "https://e.kr"])
        finally:
            check.check = orig
        doc = json.loads(out.getvalue())
        self.assertEqual(doc["compare"][0]["change"], "고쳐짐")

    # 2. 초안
    def test_draft_fills_real_values(self):
        page = ("<html lang='ko'><head><title>테스트상사 | 수산물 유통</title>"
                "<meta name='description' content='참치 유통 전문 기업 </script> 소개'>"
                "<meta property='og:image' content='/og.png'>"
                "<link rel='alternate' hreflang='ko' href='/ko/'>"
                "<link rel='alternate' hreflang='en' href='https://x.example/en/'></head></html>")
        with serve({"/": (200, "text/html", page.encode())}) as url:
            facts = {}
            check.check(url, allow_private=True, facts=facts)
        with tempfile.TemporaryDirectory() as d:
            files = check.write_draft(d, facts["page"], facts["url"])
            body = {}
            for f in files:
                with open(f, encoding="utf-8") as fh:
                    body[os.path.basename(f)] = fh.read()
        self.assertIn("# 테스트상사\n", body["llms.txt"])
        self.assertIn("> 참치 유통 전문 기업", body["llms.txt"])
        self.assertIn(f"- [ko]({url}ko/)", body["llms.txt"])
        self.assertIn("- [en](https://x.example/en/)", body["llms.txt"])
        ld = body["jsonld.html"].split(">\n", 2)[2].rsplit("\n</script>", 1)[0]
        data = json.loads(ld)
        self.assertEqual(data["@graph"][0]["image"], url + "og.png")
        self.assertEqual(data["@graph"][1]["inLanguage"], "ko")
        self.assertEqual(body["jsonld.html"].count("</script>"), 1)  # escaped in values
        self.assertIn("User-agent: GPTBot\nAllow: /", body["robots.txt"])
        self.assertIn(f"Sitemap: {url}sitemap.xml", body["robots.txt"])


@contextmanager
def redirect_out():
    buf, old = io.StringIO(), (sys.stdout, sys.stderr)
    sys.stdout, sys.stderr = buf, io.StringIO()
    try:
        yield buf
    finally:
        sys.stdout, sys.stderr = old


if __name__ == "__main__":
    unittest.main()
