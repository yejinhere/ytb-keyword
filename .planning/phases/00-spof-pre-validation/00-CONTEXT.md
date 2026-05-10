# Phase 0 Context: SPOF 사전 검증 (반나절)

**Created:** 2026-05-10
**Phase:** 0 — SPOF 사전 검증
**Goal:** 네이버 베스트 raw 데이터 1회 수집 성공 — top 20 키워드 텍스트가 raw 파일에 들어 있다

<domain>
이 phase는 **반나절 타임박스 스파이크**다. 구현이 아니라 **검증**이 본체.

검증 대상: `https://snxbest.naver.com/keyword/best?categoryId=...&ageType=WOMEN_50&...` 페이지에서 top 20 키워드(+순위+리뷰수)를 적어도 한 캠브에 대해 raw 파일로 손에 넣을 수 있는지.

이 phase가 막히면 **전체 로드맵을 재설계**해야 한다 (네이버 시드 소스 자체가 다른 형태로 가야 함). 따라서 코드 품질·구조·테스트는 일절 신경 쓰지 않는다. 결과물은 throwaway 스크립트와 raw 파일, 요약노트 1장.

Phase 1 이후로 미루는 것: 파싱·정규화·SQLite/CSV 누적·Streamlit·status 컬럼·NFC 정규화·retry 데코레이터.
</domain>

<canonical_refs>
**프로젝트 문서:**
- `.planning/PROJECT.md` — 도메인·제약·리스크
- `.planning/REQUIREMENTS.md` — DISC-01(Phase 1에서 매핑됨, Phase 0 결과 기반으로 구현)
- `.planning/ROADMAP.md` — Phase 0/1 경계
- `.planning/research/STACK.md` — Playwright 1.59 권장 근거, nodriver는 plan B
- `.planning/research/PITFALLS.md` — 셀렉터 silent failure 패턴, raw HTML 덤프 권고

**외부 URL (검증 대상):**
- 다이어트식품 + 50대 여성 (필수): `https://snxbest.naver.com/keyword/best?categoryId=50000024&sortType=KEYWORD_POPULAR&periodType=DAILY&ageType=WOMEN_50&...`
- 다이어트식품 + 50대 남성, 건강식품 + 50대 여성, 건강식품 + 50대 남성: `categoryId`/`ageType` 파라미터만 변형 (4개 캠브 매트릭스)

**향후 ref(Phase 1+에서 사용):** Playwright 공식 문서, pytrends-modern PyPI 페이지 (Phase 0과 무관)
</canonical_refs>

<decisions>

### 성공 판정 기준 (사용자 결정)

- **최소 콘텐츠:** 각 캠브에 대해 raw 파일 안에 **키워드 + 순위 + 리뷰수** 3종이 모두 들어 있어야 한다. 키워드 텍스트만 있으면 부족 — Phase 4 SIGNAL-01에서 리뷰수가 필요하므로 같은 페이지 안에 노출되는지를 Phase 0에서 확인.
- **검증 캠브 매트릭스 (4개):** 카테고리 2(건강식품, 다이어트식품) × 연령 2(50대 여성, 50대 남성)
- **필수 캠브:** 다이어트식품 + 50대 여성. 시간 부족 시 4개 다 못 잡아도 이 한 캠브만 raw로 잡히면 **합격**으로 간주.
- **시간 초과 정책:** 반나절(약 4시간)이 지나면 STOP 하지 않고 "필수 캠브 1개" 도달 여부로 판정. 필수 캠브도 안 되면 그 시점에 STOP하고 결과 보고.

### 결과물 (사용자 결정)

- **raw 파일들** — 캠브별로 보존 (구체 포맷은 아래 "Claude 재량")
- **요약노트 1장** (Markdown) — 발견된 엔드포인트/셀렉터/실패 사례 메모. Phase 1 시작 권한이 되는 인풋.
- 별도 Phase 1 재설계 제안서는 **요구하지 않음** (필요시 요약노트에 한 줄로 표시).

### 수집 경로 우선순위 (Claude 재량 — 사용자 패스)

- **1순위: DevTools Network 탭에서 백엔드 JSON API 흔적 확인**. snxbest는 SPA로 추정되므로 keyword 데이터를 fetch/XHR로 받을 가능성 높음. JSON API가 명확하면 Playwright로 그 호출만 잡거나, 가능하면 cURL로 재현.
- **2순위(차선):** Playwright headless로 페이지 전체 렌더 → DOM 셀렉터로 추출.
- **두 경로 모두 시도** — JSON API가 잡히면 곧 Phase 1에서 훨씬 안정적인 구현 가능.
- **로그인은 시도하지 않는다** — 비로그인으로 안 보이면 그 시점에 사용자에게 보고하고 결정 위임 (이건 시드 소스 자체의 가정 변경).

### 원본 저장 포맷 (Claude 재량 — 사용자 패스)

- 캠브별로 다음을 모두 보존:
  - **rendered HTML 덤프** (`page.content()`) — 셀렉터 디버깅용
  - **JSON 응답 캡처** (Playwright `page.on("response")` 훅) — API 추출 시 핵심 자료
  - **스크린샷 PNG** — 페이지가 정말 그려졌는지 시각 증거
  - **요청 헤더/쿠키 메모** — 차단 시 비교용
- 폴더: `data/phase0/<category>_<age>/` (4개 캠브 분리)
- 파일명에 타임스탬프 포함

### 차단 시 fallback 범위 (Claude 재량 — 사용자 패스)

- **반나절 타임박스 보호 우선.** 즉:
  1. Playwright 기본(headless, 일반 User-Agent) → 1회 시도
  2. 실패 시 Playwright + stealth options(viewport, locale, headers) → 1회 시도
  3. 그래도 막히면 **STOP 후 보고**. nodriver/playwright-stealth 패키지 도입은 스코프 외 — Phase 1에서 다시 결정.
- IP 로테이션·프록시·캡차 솔버 등은 시도하지 않는다.

### 다음 phase에서 처리 (스코프 외)

- 파싱 함수·dataclass 모델 — Phase 1
- SQLite/CSV 누적 저장 — Phase 1
- NFC 정규화·canonical key — Phase 1
- retry/cache/rate_limit 데코레이터 — Phase 2
- Streamlit UI — Phase 1 후반

</decisions>

<deferred>
(없음 — Phase 0 본체가 워낙 좁은 스파이크라 사이드 토픽 발생 안 함)
</deferred>

<code_context>
**재사용 가능 자산:** 없음 — greenfield, 코드베이스 비어 있음.

**다음 phase에 영향:**
- 발견된 JSON API 엔드포인트가 있으면 Phase 1 collector 설계가 단순해짐 (Playwright 비의존 가능성)
- 셀렉터 매핑은 Phase 1 `selectors.yaml`의 초안이 됨
- 차단 강도가 낮으면 Phase 1에서 stealth 라이브러리 도입을 보류해도 됨

</code_context>

<success_criteria_for_phase>
1. 다이어트식품 + 50대 여성 캠브에 대해 키워드+순위+리뷰수가 들어있는 raw 파일이 `data/phase0/`에 존재한다 (필수)
2. 4개 캠브 모두 raw 파일이 존재한다 (목표)
3. 요약노트 `.planning/phases/00-spof-pre-validation/FINDINGS.md`에 발견 엔드포인트·셀렉터·실패 사례·차단 강도 평가 1장 분량으로 작성됨
4. 반나절(4시간) 타임박스를 넘기지 않는다 — 넘기면 STOP 후 결과 보고
</success_criteria_for_phase>

---
*Context captured: 2026-05-10*
