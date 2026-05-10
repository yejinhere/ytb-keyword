# YouTube 구매전환 키워드 헌터

## What This Is

중년 대상 건강기능식품·영양제 유튜브 채널을 위한 키워드 발굴·검증 도구. 단순 트래픽이 아니라 시청자가 실제로 **물건을 사는** 콘텐츠를 만들 수 있도록, 아직 완전히 대중화되진 않았지만 검색·구매가 함께 상승하는 신흥 트렌드 키워드를 잡아낸다. 본인이 로컬 맥북에서 직접 돌리는 1인용 도구.

## Core Value

**구매 전환이 따라오는 신흥 트렌드 키워드를, 콘텐츠를 만들기 전에 미리 검증할 수 있어야 한다.**

검색량이 많아도 구매로 이어지지 않는 키워드, 또는 이미 포화된 키워드는 의미가 없다. "구매가 같이 따라오는, 지금 막 떠오르는 키워드"를 잡는 것이 이 도구의 존재 이유다.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] 네이버플러스 스토어 베스트 키워드 페이지(50대 이상 + 식품>다이어트식품)에서 후보 키워드 자동 발굴
- [ ] 발굴된 키워드 중 사용자가 픽한 후보를 구글 트렌드 + 유튜브 자체 신호(검색·상위 영상 조회수 추세)로 검증
- [ ] 트렌드 스코어링: 4주 상승률(1차/2차 미분으로 가속도 포함) + 작년 동기 대비 시즌성 보정
- [ ] 100~300개 키워드 풀을 SQLite에 누적, 시계열 추적
- [ ] 가벼운 웹 UI(Streamlit 등)에서 키워드 리스트 + 점수 + 클릭 시 상세 뷰
- [ ] 상세 뷰: 검색량/관심도 12주 추세 그래프, 유튜브 상위 10개 영상 리스트(조회수·채널·업로드일), 네이버플러스 스토어 해당 카테고리 베스트 페이지 링크
- [ ] 정기 리포트(이메일/노션/슬랙 중 1택)로 주간 푸시
- [ ] 필요할 때만 수동 트리거로 데이터 수집·갱신 실행
- [ ] 네이버 공식 API 키 없이 동작 (스크래핑 중심으로 우회)

### Out of Scope

- 쿠팡·11번가 등 커머스 랭킹 데이터 — 사용자가 의도적으로 제외, 네이버 생태계로 충분히 검증 가능하다고 판단
- 유튜브 댓글 LLM 감성·구매의도 분석 — 비용·복잡도 대비 효용 불확실, v2 고려
- 콘텐츠 앵글 LLM 자동 제안 — v2 고려, 일단 데이터 검증에 집중
- 다중 사용자 / SaaS 제공 — 1인용 로컬 도구로 한정
- 모바일 앱 — 로컬 맥북 + 가벼운 웹 UI로 충분
- 라이프스타일·뷰티·IT 등 다른 카테고리 — 중년 건강·영양제 도메인 전용
- "수요/공급 비율" 스코어링(영상 적은 골든존 찾기) — 이 도메인에서는 영상 많은 키워드가 오히려 검증된 수요·전환 신호

## Context

**도메인:** 중년(50대 이상) 건강기능식품·영양제. 환절기·신년 다이어트 등 시즌성이 강하고, 방송·인플루언서 노출로 급등 패턴이 잦은 카테고리. 영상 수가 많다는 것은 이미 시장 검증된 수요·광고 단가·제휴 전환이 잘 되는 신호로 해석.

**핵심 시드 소스:** 네이버플러스 스토어 베스트 키워드 페이지
- URL 예시: `https://snxbest.naver.com/keyword/best?categoryId=50000024&sortType=KEYWORD_POPULAR&periodType=DAILY&ageType=WOMEN_50&...`
- 50대 이상 여성+남성, 식품>다이어트식품 카테고리 복합 분석
- 동적 렌더링(JS) 페이지로 추정 — Playwright 등 헤드리스 브라우저 필요 가능성

**검증 신호:**
- 구글 트렌드(pytrends) — 한국 지역 한정 검색량 추세
- 유튜브 Data API v3 — 키워드 검색 시 상위 영상 조회수·업로드일·채널, 영상 수 추세

**스코어링 공식 (초안):**
1. 4주 상승률 + 가속도(2차 미분) — 꺾이는지 vs 더 가팔라지는지
2. 작년 동기 대비 시즌성 보정 — 환절기·신년 등 표준 패턴과 비교해 진짜 신규 트렌드인지 구분
3. 유튜브 영상 수는 양의 가중(이 도메인 특수)

**사용 시나리오:** 주 1회 콘텐츠 기획 시 도구를 열어 → 자동 발굴된 신흥 키워드 리스트 훑어 → 점수 높은 5~10개 픽 → 상세 뷰에서 추세·경쟁 영상·네이버 베스트 링크 확인 → 다음 영상 주제 결정.

## Constraints

- **Tech stack**: Python + Streamlit(또는 FastAPI+간단 HTML) — 스크래핑·시계열 데이터 처리가 압도적 비중, 본인이 익숙한 환경
- **Storage**: SQLite 로컬 파일 — 100~300개 키워드 시계열, 클라우드 비용 0원
- **Deployment**: 로컬 맥북/PC만, 클라우드 배포 없음
- **API 의존성**: 네이버 공식 검색 API 키 사용 안 함 — 스크래핑(Playwright)으로 우회
- **유료 의존성 금지**: Sezzle·Bluekai 등 유료 트렌드 도구 사용 안 함, 모두 무료 수단으로 해결
- **유튜브 API 쿼터**: YouTube Data API v3 일일 10,000 유닛 제한 — 검색·영상 메타 호출에 신중한 캐싱·배치 필요
- **개인 사용**: 1인용, 다중 사용자·인증·결제 등 SaaS 기능 불필요

## Risks

- **네이버플러스 스토어 스크래핑 차단·셀렉터 깨짐**: 동적 페이지 구조 변경 시 시드 발굴 끊김. → Playwright + 명시적 wait, 셀렉터 변경 감지 알림, 실패 시 마지막 성공 데이터 fallback
- **YouTube API 쿼터 초과**: 100~300개 키워드를 매일 풀 갱신 시 한도 위험. → 검색 결과 24시간 캐싱, 변동 감지된 키워드만 재호출, "필요할 때만 수동" 정책으로 완화
- **pytrends 비공식 API 차단**: 구글이 트래픽 패턴 감지 시 일시 차단 가능. → 요청 간격 조절, 실패 시 재시도 + 캐시
- **시즌성 보정에 필요한 작년 데이터 부재**: 첫 운영 시점에는 비교 기준 없음. → 초반엔 단순 4주 추세만 사용, 데이터 누적 후 시즌성 가중 활성화

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 1인용 로컬 도구로 한정 | 본인 채널 운영용 — SaaS화 시 인증·결제·운영 부담만 늘어남 | — Pending |
| 네이버 공식 API 미사용 | 사용자가 명시적으로 "없이도 되도록" 요구 — 키 발급·쿼터 관리 부담 제거 | ⚠️ Revisit (스크래핑 차단 빈발 시) |
| 시드 = 네이버플러스 스토어 베스트 (50대+다이어트식품) | 도메인·타겟 연령에 가장 정밀한 시드 — 타 카테고리 노이즈 제거 | — Pending |
| 영상 수 = 양의 신호 (수요 검증) | 이 도메인은 영상 많은 키워드가 오히려 광고·제휴 전환이 잘 됨 — 골든존 가설 부적합 | — Pending |
| 트렌드 스코어 = 4주 상승률+가속도 + 시즌성 보정 | 단순 상승률은 시즌 효과 오인 위험, 가속도는 진짜 신규 트렌드 식별 | — Pending |
| 콘텐츠 앵글 LLM 제안은 v2로 | MVP에서는 데이터 검증에 집중 — LLM API 키·비용 도입 미루기 | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-10 after initialization*
