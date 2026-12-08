# kr-ai-notice-geo-fix

**한국 사이트를 AI 에이전트가 읽을 수 있게 만드는 점검·수정 스킬.**

예전 SEO가 구글 검색 로봇을 위한 것이었다면, 이제는 한국어 AI 요약과 에이전트가 내 사이트를 읽고 이해하는지가 중요합니다. 이 스킬은 사이트 URL 하나를 넣으면 AI 고지, llms.txt, 구조화 데이터, 다국어 입구를 점검하고, 부족한 부분은 복사해 쓸 수 있는 패치로 만들어 줍니다. 점수만 주고 끝나지 않습니다.

## 이런 분께
- 한국 서비스를 운영하는 1인·소규모 팀
- AI 검색·요약에서 내 서비스가 어떻게 읽히는지 궁금한 분
- 다국어 사이트의 언어별 입구를 정리하고 싶은 분

## 점검 항목
1. AI 고지 문구 존재 여부와 위치
2. llms.txt (언어별 섹션 포함)
3. 구조화 데이터 JSON-LD
4. 제목 구조(h1)와 첫 화면 텍스트
5. 메타 title·description, og:title·og:description(카카오톡·네이버 미리보기)
6. robots.txt의 AI 크롤러 정책 — 크롤러별 「허용/차단/명시 없음」
7. html lang·hreflang (단일 언어 사이트는 「해당 없음」)

## 출력 예시 (익명 사례)
기본 SEO는 잘 되어 있던 7개 언어 사이트를 점검한 결과:

| 항목 | 상태 |
|---|---|
| 제목·설명 | 통과 |
| hreflang 다국어 | 통과 |
| robots.txt + 사이트맵 | 통과 |
| llms.txt | 없음 → 7개 언어 입구 패치 생성 |
| JSON-LD | 없음 → WebApplication 패치 생성 |
| AI 고지 | 확인 못 함 |

오래 운영된 기업 홈페이지를 점검한 결과:

| 항목 | 상태 |
|---|---|
| 접속 | https 접속 끊김, http로만 열림 |
| title·meta description | 없음 |
| html lang·hreflang | 없음 |
| JSON-LD | 없음 |
| llms.txt·robots.txt | 없음 (404) |
| AI 고지 | 확인 못 함 |

검색과 AI 에이전트 양쪽에서 거의 보이지 않는 상태였습니다.

점검 결과는 메신저에 그대로 붙여넣을 수 있는 카드로 나오고, 항목마다 수정 예시가 함께 붙습니다:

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

자동으로 판단할 수 없는 항목(AI 고지 등)은 고칠 목록에 넣지 않고 「직접 확인」으로 따로 안내합니다. 패치를 적용한 뒤 같은 명령으로 다시 점검해 결과를 비교하세요. 실제 실행 결과 예시는 [`examples/example.com.txt`](examples/example.com.txt)에 있습니다.

## 사용법

Quick Start (Python 3.8+, 표준 라이브러리만 사용):

```bash
git clone https://github.com/CUTEKOREA/kr-ai-notice-geo-fix && cd kr-ai-notice-geo-fix && python3 scripts/check.py --pretty https://example.com
```

에이전트(Claude Code 등)에서 쓸 때는 사이트 URL과 함께 "kr-ai-notice-geo-fix로 점검해줘"라고 말하세요.

옵션:
- `--pretty`: 메신저에 붙여넣기 좋은 카드 형식으로 출력
- `--no-browser-ua`: 브라우저 UA 재시도 끄기 (아래 참고)

### 접속 방식 (User-Agent)
처음에는 `kr-ai-notice-geo-fix/0.3`이라는 도구 이름으로 접속합니다. 사이트가 접속을 끊거나 403·406·429로 막으면 일반 브라우저(Chrome) User-Agent로 **한 번 더** 접속합니다. 봇 차단 때문에 점검 자체가 안 되는 경우를 줄이려는 것이지만, 사이트 운영자의 차단 의사를 우회하는 동작이기도 합니다. 내 사이트가 아니거나 원치 않으면 `--no-browser-ua`로 끄세요.

### 안전장치
- http/https 주소만 점검합니다.
- 사설망·루프백·링크로컬 등 내부 주소로 해석되는 호스트는 점검하지 않습니다(리다이렉트 포함).

### 테스트
```bash
python3 -m unittest discover -s tests
```

## 원칙
- 법률 자문을 하지 않습니다. 고지 필요 여부는 「확인 못 함」으로 남깁니다.
- 사이트를 임의로 수정·게시하지 않습니다. 패치는 제안까지만 만듭니다.
- 실제 사이트 주소는 예시에 노출하지 않습니다.
