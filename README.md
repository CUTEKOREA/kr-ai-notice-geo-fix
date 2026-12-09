![kr-ai-notice-geo-fix — Can AI agents read your Korean site?](assets/banner.jpg)

**English** · [한국어](README.ko.md)

**Check whether AI agents can read your Korean site, and get copy-paste fixes for what is missing.**

Traditional SEO focused on Google’s crawlers; now it also matters whether Korean-language AI summaries and agents can read and understand your site. Give this skill a site URL, and it checks AI-use notices, llms.txt, structured data, and multilingual entry points, then generates copyable patches for anything missing. It does not stop at a score.

![Terminal output for example.com: 16 checks, fixes with copy-paste examples, and items to check by hand](assets/demo.png)

Unedited run on https://example.com, shortened in the middle. Full text: [`examples/example.com.txt`](examples/example.com.txt).

## Who it's for

- Solo developers and small teams running Korean services
- Anyone curious about how AI search and summaries read their service
- Anyone who wants to organize language-specific entry points for a multilingual site

## What it checks

1. Whether an AI-use notice exists and where it appears
2. llms.txt, including language-specific sections
3. JSON-LD structured data
4. Heading structure (h1) and text visible on the first screen
5. Meta title and description, og:title and og:description (KakaoTalk and Naver link previews)
6. AI crawler policies in robots.txt — “allowed/blocked/not specified” for each crawler
7. html lang and hreflang (“not applicable” for single-language sites)
8. Indexing restrictions and preferred URLs — noindex in meta robots or X-Robots-Tag, canonical (missing, self-referencing, or another URL), and whether URLs with and without www lead to the same destination
9. Empty HTML — suspected JavaScript rendering when the body text in the server’s HTML response (excluding scripts and styles) is fewer than 200 characters

Items 8–9 may reflect intentionally private pages or app-style interfaces. They are labeled “check your policy” or “check rendering” and added to the “check manually” list, rather than treated as errors.

## Example output (anonymised cases)

Results for a site in 7 languages with good basic SEO:

| Item | Status |
|---|---|
| Title and description | Pass |
| Multilingual hreflang | Pass |
| robots.txt + sitemap | Pass |
| llms.txt | Missing → patch generated for entry points in 7 languages |
| JSON-LD | Missing → WebApplication patch generated |
| AI-use notice | Not verified |

Results for a long-running corporate website:

| Item | Status |
|---|---|
| Connection | https connection dropped; accessible only over http |
| title, meta description | Missing |
| html lang, hreflang | Missing |
| JSON-LD | Missing |
| llms.txt, robots.txt | Missing (404) |
| AI-use notice | Not verified |

The site was barely visible to either search engines or AI agents.

Results come as a card you can paste directly into a messenger, with suggested fixes for each item.

The tool currently prints its report in Korean.

```text
🔍 AI·검색 노출 점검 — https://example.co.kr

❌ title: 없음
❌ llms.txt: 없음 (응답 404)
✅ robots.txt: 통과

🛠 이렇게 고치는 건 어때요?
1. title 태그 추가
   예: <title>회사명 | 핵심 사업 한 줄</title>
2. llms.txt 추가 (AI 에이전트용 입구)
   예: # 회사명
   > 한 줄 소개
   - 주요 사업: ...

👀 직접 확인이 필요한 항목
- AI 고지(첫 화면): AI 고지 문구는 자동으로 못 찾았습니다. 필요 여부는 법률 판단이라 직접 확인하세요.
```

Items that cannot be assessed automatically, such as AI-use notices, are listed separately under “check manually” instead of being added to the fixes. After applying patches, run the same command again to compare results. An example from an actual run is available in [`examples/example.com.txt`](examples/example.com.txt).

## Usage

Current version: **v0.3** — adds before/after comparison JSON (`--json`, `--save`, `--compare`), drafts populated with actual values (`--draft`), indexing restriction and preferred URL checks, and empty HTML detection.

### Quick Start

Python 3.8+, standard library only:

```bash
git clone https://github.com/CUTEKOREA/kr-ai-notice-geo-fix && cd kr-ai-notice-geo-fix && python3 scripts/check.py --pretty https://example.com
```

To use it through an agent, ask your agent (Claude Code, Codex, ...) "check <url> with kr-ai-notice-geo-fix".

### Options

- `--pretty`: Print a card suitable for pasting into a messenger.
- `--no-browser-ua`: Disable retries with a browser UA (see below).
- `--json`: Print JSON containing rule IDs, statuses, and evidence.
- `--save <file>`: Save the same JSON to a file as a record before making fixes.
- `--compare <previous JSON>`: Compare each item with a previous result and show “fixed / worse / unchanged”. Items whose status changes to a “needs checking” category are labeled “changed (judgment deferred).”
- `--draft <folder>`: Create 3 draft files populated with actual values from the checked page (title, description, og tags, hreflang URLs, html lang): `llms.txt`, `jsonld.html` (Organization and WebSite JSON-LD), and `robots.txt` (an AI crawler allow snippet + a sitemap line). Nothing is written to the site; values that cannot be filled in are left as `TODO:`.

`--save`, `--compare` and `--draft` accept only one URL.

### Before/after example

```bash
python3 scripts/check.py --save before.json https://example.co.kr     # before fixing
python3 scripts/check.py --draft draft/ https://example.co.kr         # make drafts → review, then apply to the site
python3 scripts/check.py --pretty --compare before.json https://example.co.kr   # after fixing
```

### What the JSON stores

The saved JSON contains only rule IDs, statuses, a single line of evidence (such as the first 80 characters of the title and description), and the checked URL (with the query and anything after # removed). It does not store the full page source or personal information.

## About llms.txt

llms.txt is a **guide file** that tells AI agents how a site is organized. It is not yet an agreed standard, and adding it does not guarantee greater visibility in search or AI answers. This tool makes no such promise.

## User-Agent behaviour

The tool initially connects using `kr-ai-notice-geo-fix/0.3` as its User-Agent. If the site drops the connection or blocks it with 403, 406 or 429, it retries **once** with a regular browser (Chrome) User-Agent. This reduces cases where bot blocking prevents a check, but it also bypasses the site operator’s intent to block access. Disable it with `--no-browser-ua` if you do not own the site or do not want this behaviour.

## Safety

- Only http/https URLs are checked.
- Hosts that resolve to internal addresses, such as private-network, loopback or link-local addresses, are not checked, including through redirects.

## Limits

- Only the HTML returned by the server is inspected. The tool does not run a browser, so JavaScript-rendered pages can only be flagged as “check rendering.”
- noindex, canonical and www checks cover only the initial page. The tool does not crawl the entire site.
- If a site has no corresponding www or non-www URL, the result is “not verified.” You can ignore this if that URL is unused.
- The draft robots.txt snippet is an example that allows AI crawlers. Do not use it if blocking them is intentional.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Principles

- No legal advice. Whether an AI-use notice is required remains “not verified.”
- No automatic site changes or publishing. Patches are provided only as suggestions (local draft files).
- Actual site URLs are not exposed in examples.
