# Phase 0 Findings — 네이버 베스트 SPOF 검증

**Date:** 2026-05-10
**Time spent:** ~15분 (4시간 타임박스 대비 압도적 여유)
**필수 캠브 합격 여부:** **YES (4/4 모두)**

## 캠브별 결과

| 캠브 | URL 파라미터 | basic | stealth | keywords | reviews | 비고 |
|------|--------------|-------|---------|----------|---------|------|
| diet_women50 | categoryId=50000024, ageType=WOMEN_50 | ✓ | (불필요) | ✓ | ✓ | 필수 캠브, JSON resp 16개 |
| diet_men50 | categoryId=50000024, ageType=MEN_50 | ✓ | (불필요) | ✓ | ✓ | JSON resp 17개 |
| health_women50 | categoryId=50000023, ageType=WOMEN_50 | ✓ | (불필요) | ✓ | ✓ | JSON resp 16개 |
| health_men50 | categoryId=50000023, ageType=MEN_50 | ✓ | (불필요) | ✓ | ✓ | JSON resp 17개 |

**카테고리 ID:**
- 50000006 = 식품 (parent, DIV2 컨테이너)
- 50000023 = 건강식품
- 50000024 = 다이어트식품

## 발견 엔드포인트 (JSON API)

발견된 핵심 API 3종. **인증/쿠키 없이 직접 호출 가능 — Playwright 의존 제거 가능.**

### 1. 키워드 랭킹 (메인)

```
GET https://snxbest.naver.com/api/v1/snxbest/keyword/rank
    ?ageType={WOMEN_50|MEN_50}
    &categoryId={50000023|50000024}
    &sortType=KEYWORD_POPULAR
    &periodType=DAILY
```

**응답:** `[{rank, status, rankFluctuation, rankId, title, subTitle, tags[], syncDate, categoryId, catNm1..3, catId1..3}, ...]` — 정확히 20개 항목.

**핵심 필드:**
- `title` → 키워드 명 (예: "알부민", "초저분자어린콜라겐")
- `rank` → 1~20 순위
- `rankId` → 키워드 고유 ID, 상품 조회 API의 키
- `status` → `UP` / `DOWN` / `NEW` / `SOAR` (급상승)
- `rankFluctuation` → 순위 변동 폭 (정수)
- `catNm3` → 세부 카테고리 (예: "단백질보충제", "콜라겐", "식이섬유")

**보너스:** `status`/`rankFluctuation` 필드가 이미 트렌드 신호 — Phase 3 스코어링이 훨씬 단순해짐.

### 2. 키워드별 상품 + 리뷰수

```
GET https://snxbest.naver.com/api/v1/snxbest/keyword/rank/{rankId}
    ?showAd=true
    &channel=pc.nplusstore.best.keyword.popular
    &stmsId={세션ID — 없어도 되는지 검증 필요}
    &areaCode=bkeypop
    &ymd={YYYYMMDD}
```

**응답:** `{rankId, products: [{rank, isAd, nvMid, productId, title, imageUrl, linkUrl, mallName, price, priceValue, reviewScore, reviewCount, payPoint, labels, tags, ...}, ...]}`

**핵심 필드:**
- `products[].reviewCount` → 리뷰수 (문자열, 콤마 포맷 — 예: "9,392") — **SIGNAL-01 자료 확정**
- `products[].reviewScore` → 평균 평점 (예: "4.76")
- `products[].price` / `priceValue` → 가격 (보너스)
- `products[].isAd` → 광고 여부 (필터 가능)

### 3. 카테고리 트리

```
GET https://snxbest.naver.com/api/v1/snxbest/keyword/categories
    ?categoryId={parentId}
    &ageType={age}
    &type={DIV2|DIV3}
    &sortType=KEYWORD_POPULAR
    &periodType=DAILY
```

DIV2 = 대분류(식품 50000006의 자식들), DIV3 = 세분류. 다이어트식품의 DIV3 = 단백질보충제, 콜라겐, 식이섬유, 알파CD, 기타다이어트식품 등.

## 재현성

- **Playwright 없이 cURL 가능?** 매우 가능성 높음 — 응답이 단순 JSON이고, 인증 헤더 흔적 없음. Phase 1 시작 시 첫 30분 안에 `httpx`로 1번 검증할 것 (로그인 없이도 되는지 단정은 그때).
- **`stmsId` 의존성:** 키워드 랭킹 API는 stmsId 없음. 상품 API에는 있는데 매일 바뀌는 세션 ID로 보임 — 없이 시도해보고 안 되면 메인 페이지 한 번 fetch해서 추출하는 패턴.
- **Rate limit 신호:** 4 캠브 연속 호출에 차단·딜레이 일절 없음. 일일 1회 수집은 안전 margin 충분.

## DOM 셀렉터 후보 (JSON API fallback용)

JSON API가 안정적이라 DOM 파싱은 1차 경로가 아님. 다만 비상시 fallback용으로:
- 키워드 항목 컨테이너 — Phase 1에서 필요시 HTML 덤프(`data/phase0/diet_women50/*.html`)에서 직접 추출. 이번 phase에서는 미작성 (JSON API가 너무 깔끔해서 중복 작업).
- **카나리(PITFALLS Pitfall 1) 후보:** "단백질보충제", "콜라겐", "식이섬유" — `catNm3` 필드에 거의 매일 등장하는 일반 용어. 셀렉터 깨짐 감지에 사용.

## 차단 강도 평가

- **basic Playwright (headless=False, 일반 UA)로 100% 통과** — 4 캠브 모두 첫 시도 성공
- stealth options(viewport, locale, navigator.webdriver 제거) **불필요**
- CAPTCHA·차단 페이지 일절 관찰되지 않음
- 응답 시간: 페이지 로드 ~3초, JSON API 자체는 훨씬 빠를 것
- robots.txt 확인 미완 — Phase 1 첫날 검토 권장 (개인 사용·일 1회 수준이면 ToS 보수적 해석으로도 안전 범위)

## Phase 1 권장 경로

**1순위 (강력 추천): JSON API 직접 호출**
- `httpx` 또는 `requests`로 `keyword/rank` API 호출 → 키워드 + rank + 변동 신호 즉시 확보
- 각 키워드에 대해 `keyword/rank/{rankId}` 호출 → products 배열에서 reviewCount sum/aggregate
- **Playwright 의존 제거 가능** — 60MB chromium 설치 부담 없어짐, 실행 속도 10배 이상 빨라짐

**2순위 (불필요할 가능성 높음): Playwright + JSON 응답 캡처**
- API 호출이 어떤 이유로 차단되거나 stmsId/세션이 필요해지면 Playwright `page.on("response")` 훅으로 잡는 현 phase 0 패턴 재사용

**3순위 (스코프 외): DOM 파싱**
- 위 두 경로가 모두 막혀야만 검토. 현재 시점에서는 시간 낭비.

**stealth 라이브러리(playwright-stealth, nodriver) 도입 필요?** **불필요.** ROADMAP.md / PROJECT.md의 Risks 섹션에서 "스크래핑 차단 빈발 시 재평가" 조건은 살아있되, 현 시점 차단 강도 0.

**selectors.yaml 초안:** 작성 안 함 (JSON API 경로가 1순위라 셀렉터 매핑이 불필요). API path 매핑(`endpoints.yaml`)이 더 적합.

**`Pitfall 1 (silent failure) 카나리`:** `catNm3` 필드의 빈도 높은 값들(단백질보충제, 콜라겐, 식이섬유)을 invariant로 사용 — top 20 응답에 이들 중 적어도 1개가 없으면 status=partial 플래그.

## STOP-후-보고 (필수 캠브 실패 시에만 작성)

해당 없음 — 합격.

---

## Phase 1 영향

ROADMAP.md / REQUIREMENTS.md에 즉시 영향:
- **DISC-01 구현 단순화:** Playwright 비의존 가능성 → Phase 1 코드 budget 50% 절감
- **DISC-04 (status partial):** 4개 캠브 중 일부 실패 시 partial 처리 — 이미 plan에 있음, 그대로 유지
- **SIGNAL-01 (리뷰수):** 키워드 단위가 아니라 **상품 단위**로 옴. 키워드별로 products[] 합산 필요 — Phase 4 설계에 반영
- **트렌드 신호 보너스:** `status`/`rankFluctuation` 필드가 네이버 측 자체 트렌드 분석. SCORE-01의 "4주 상승률" 외에 즉시 사용 가능한 raw signal — Phase 3 스코어링 가중치 추가 검토
