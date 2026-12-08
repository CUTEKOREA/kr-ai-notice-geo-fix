---
name: kr-ai-notice-geo-fix
description: 한국 사이트의 AI 고지와 GEO(생성형 검색 노출)를 점검하고, llms.txt·구조화 데이터·메타 정보를 고치는 스킬. 사이트 URL을 주면 점검표와 수정 패치를 만든다.
---

# kr-ai-notice-geo-fix (프로토타입 v0.3)

## 언제 쓰나
- 한국 서비스를 운영하는 1인·소규모 팀이 AI 검색(생성형 답변)과 국내 검색에서 자기 서비스가 어떻게 읽히는지 점검할 때.
- AI 기본법 관련 고지 문구가 사이트에 있는지 확인할 때. 법률 해석은 하지 않고, 고지 존재 여부만 점검한다.

## 입력
- 사이트 URL 1개. 로그인·개인정보 입력 금지.

## 점검 항목
1. AI 고지: AI 사용·생성 콘텐츠 고지 문구 존재 여부와 위치.
2. llms.txt: 루트에 있는지, 서비스 설명·핵심 페이지 링크가 있는지.
3. 구조화 데이터: JSON-LD(Organization, Product, FAQ) 존재와 필수 필드.
4. 제목 구조: h1 1개, 서비스명·핵심 가치가 첫 화면 텍스트에 있는지.
5. 메타: title·description 한국어, og:title·og:description(카카오톡·네이버 미리보기), 가격·지역 정보가 텍스트로 있는지.
6. robots.txt: AI 크롤러별 허용/차단/명시 없음. 네이버 Yeti(Yeti)가 막혀 있지 않은지.

### 스크립트가 자동으로 보는 것
접속(https/http), title, meta description, og:title·og:description, h1 개수, html lang, hreflang(단일 언어면 「해당 없음」), JSON-LD 존재·@type, AI 고지 문구 패턴, llms.txt(HTML 대체 페이지는 「없음」), robots.txt의 AI 크롤러별 `Disallow: /`, sitemap 명시.

### 에이전트가 눈으로 보는 것
- AI 고지: 패턴에 걸린 문구가 실제 고지인지, 못 찾았다면 푸터·약관 등에 있는지.
- 첫 화면 텍스트에 서비스명·핵심 가치·가격·지역이 텍스트로 있는지(이미지 속 글자는 못 읽힘).
- JSON-LD 필수 필드(name·url·logo 등)가 채워져 있는지.
- robots.txt에서 네이버 Yeti·Googlebot 등 검색 크롤러를 막고 있지 않은지, AI 크롤러 차단이 의도한 것인지.
- og:image가 있고 실제로 열리는지.

## 출력
- 항목별 통과/미흡/없음 표.
- 미흡 항목마다 복사해 쓸 수 있는 수정 패치(HTML/텍스트 조각).
- 수정 후 재점검 결과.

## 금지
- 점수만 주고 끝내지 않는다. 반드시 패치를 함께 낸다.
- 법률 자문을 하지 않는다. 고지 필요 여부는 「확인 못 함」으로 남긴다.
- 사이트를 임의로 수정·게시하지 않는다. 패치는 제안까지만.

## 검증 계획
- 실제 한국 사이트 3곳에 적용해 점검 정확도와 패치 적용 가능성을 확인한다.
- `python3 -m unittest discover -s tests`로 회귀 테스트를 돌린다.

## 실행 방법 (v0.3)
1. `python3 scripts/check.py --pretty <사이트 URL>`로 자동 점검을 먼저 돌린다. 표준 라이브러리만 쓴다. 차단 시 브라우저 UA로 1회 재시도하며, 사용자가 원치 않으면 `--no-browser-ua`.
2. 결과 표에서 미흡·없음 항목마다 이유 한 줄과 패치를 붙인다. 「해당 없음」은 고치지 않는다.
3. AI 고지는 패턴 매칭이라 오탐이 있을 수 있다. 발견 시 원문을 눈으로 확인하고, 못 찾으면 「확인 못 함」으로 남긴다. 「확인 못 함」은 고칠 항목이 아니라 직접 확인 안내로 따로 적는다.
4. 다국어 사이트는 hreflang 목록을 근거로 llms.txt에 언어별 섹션을 만든다.

## 점검 기준 (근거)
- llms.txt: AI 에이전트용 사이트 안내 파일 관행.
- AI 크롤러: GPTBot, ClaudeBot, PerplexityBot, Google-Extended, CCBot 등 robots.txt User-agent 그룹별 `Disallow: /` 여부.
- 네이버: 검색 로봇 Yeti 허용 여부, og 태그(네이버·카카오톡 미리보기).
- JSON-LD: Organization, WebApplication, FAQ 등 타입 존재 여부.
