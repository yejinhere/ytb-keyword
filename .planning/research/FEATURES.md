# Feature Research

**Domain:** YouTube 키워드 리서치 + 구매전환 신호 추적 (1인용 로컬 도구, 50대 건강기능식품 도메인)
**Researched:** 2026-05-10
**Confidence:** MEDIUM-HIGH (기성 도구 기능은 공개 자료 기반으로 검증, 구매전환 신호 부분은 도메인 가설)

## Feature Landscape

이 카테고리에서 비교 대상은 두 축으로 나뉜다.

- **유튜브 SEO 도구:** VidIQ, TubeBuddy, vidIQ Boost, Morningfame
- **검색 키워드 리서치 도구:** Google Trends, Keywords Everywhere, Exploding Topics, Glimpse, Ahrefs, Semrush
- **한국어 키워드 도구:** 블랙키위, 키워드사운드, 키워드마스터, 판다랭크, 썸트렌드, M-자비스

이 도구는 **유튜브 SEO 도구 + 검색 트렌드 도구의 교집합**에, 추가로 **커머스 베스트셀러 시드(네이버플러스 스토어)**와 **인위 트래픽 감지**를 얹는 1인용 도메인 특화 변종이다.

### Table Stakes (Users Expect These)

이 카테고리에서 "있어야 진입선"인 기능들. 본인 1인이 사용자라도, 본인이 매주 도구를 열었을 때 **없으면 짜증나는** 기능들.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| 키워드 리스트 뷰 (정렬·검색·필터) | 모든 키워드 도구의 기본. 점수·날짜·카테고리로 정렬 못 하면 데이터 쓸모없음 | LOW | Streamlit `st.dataframe`로 충분 |
| 시계열 트렌드 차트 (12주~12개월) | 블랙키위·구글 트렌드·VidIQ 모두 제공. 추세 시각화 없으면 "상승 중"을 직관 판단 불가 | LOW | matplotlib/plotly + pytrends 데이터 |
| 검색량(또는 관심도 지수) 표시 | 절대 검색량 또는 정규화 점수. Glimpse가 절대값 강조하는 것처럼 1인 도구도 단위는 노출 필요 | MEDIUM | 네이버 공식 API 안 쓰므로 pytrends 정규화 0~100만 가능, 절대값은 없음 — 명시 필요 |
| 연관·확장 키워드 제안 | 블랙키위·VidIQ·TubeBuddy 모두 제공. 시드 키워드 1개에서 가지치기 못 하면 발굴 효율 급락 | MEDIUM | 네이버 자동완성 스크래핑 또는 유튜브 검색 자동완성, v1은 베스트 페이지 키워드만으로도 OK |
| 유튜브 상위 영상 리스트 (조회수·구독자·업로드일) | VidIQ·TubeBuddy 핵심. "이미 누가 만들었나, 어떤 채널이 먹고 있나" 판단용 | MEDIUM | YouTube Data API v3 `search.list` + `videos.list` + `channels.list` (쿼터 약 100/검색) |
| 경쟁도 지표 (영상 수·발행량) | 블랙키위 "콘텐츠 포화 지수", VidIQ "competition score". 단 이 도메인은 양의 신호로 해석 — 표시 방식 반대 | LOW | YouTube `search.list` totalResults |
| 데이터 새로고침 / 마지막 갱신 시각 표시 | 모든 데이터 도구 기본. "이 데이터 언제 거임?" 보이지 않으면 신뢰 무너짐 | LOW | 파일 mtime 또는 메타 JSON |
| CSV/JSON 내보내기 | 본인이 외부 노션·시트로 옮길 수 있어야 함. 데이터 도구의 위생 기능 | LOW | pandas to_csv |

### Differentiators (Competitive Advantage)

기성 도구가 **하지 않는** 것들. 이 도구의 존재 이유.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **네이버플러스 스토어 베스트 시드 자동 발굴 (50대+다이어트식품)** | 어떤 기성 도구도 한국 커머스 베스트셀러를 시드로 안 씀. 도메인·연령·카테고리 정밀 타겟팅이 도구 정체성 | HIGH | 동적 페이지(JS 렌더링) — Playwright 필요. 셀렉터 깨짐 리스크 상시. v1 필수 |
| **리뷰수 증가율 기반 인위 트래픽 감지** | "검색은 뜨는데 리뷰가 한 자릿수 → 광고 부스팅 의심"을 자동 플래그. 구매전환 키워드 도구의 핵심 차별점 | HIGH | 베스트 페이지 노출 상품의 리뷰수를 매일 스냅샷, 이상 증가율 탐지. 상품 단위 추적 필요 |
| **스코어링: 4주 상승률 + 가속도(2차 미분) + 시즌성 보정** | 단순 상승률만 보는 Glimpse·Exploding Topics와 달리, 작년 동기 비교로 시즈널 vs 신규 트렌드 분리 | MEDIUM | numpy diff로 1·2차 미분, 작년 같은 주차 평균 대비. 단 v1 시점엔 작년 데이터 부재 → 점진 활성화 |
| **영상 수 = 양의 가중 (도메인 특화 스코어링)** | VidIQ·TubeBuddy는 "경쟁 적은 골든존" 추구. 이 도메인은 정반대 — 영상 많은 키워드가 광고·제휴 전환 검증 신호 | LOW | 가중치 부호만 반대. 구현 자체는 간단, 발상이 차별점 |
| **시즈널 vs 신규 트렌드 자동 라벨링** | 환절기·신년 다이어트 같은 매년 반복 패턴인지, 진짜 신규 급등인지 자동 분류. Glimpse가 유사 기능 있으나 한국·도메인 데이터로는 없음 | MEDIUM | 작년 동기 대비 z-score, 임계값 라벨. 데이터 누적 후 가능 |
| **베스트 페이지 직링 + 카테고리 컨텍스트** | 기성 도구는 "검색량 데이터"만 줌. 이 도구는 클릭 한 번에 실제 커머스 베스트 페이지로 이동 → 어떤 상품이 끌어올리고 있는지 즉시 확인 | LOW | URL 저장만 하면 됨 |
| **수동 트리거 검증 흐름 (자동 시드 + 수동 픽 검증)** | 기성 도구는 검색마다 쿼터 소모. 이 도구는 시드는 자동, 사용자가 픽한 5~10개만 유튜브 API 호출 → 일일 10K 쿼터로 충분 | MEDIUM | UI에서 체크박스 + "검증 실행" 버튼. 캐싱 24h |
| **주간 리포트 푸시 (이메일/노션/슬랙 1택)** | 도구를 매일 안 열어도 푸시로 받음. VidIQ·TubeBuddy 일부 알림 있으나 한국 도메인·이메일/노션은 없음 | MEDIUM | 1택만 구현하면 LOW. v1.x 정도 |
| **로컬 파일 시계열 누적 (top 20 매일 스냅샷)** | 기성 도구는 SaaS — 사용자가 데이터 소유 못 함. 이 도구는 모든 raw 데이터가 사용자 디스크에 남음 | LOW | 일자별 CSV/JSON. 백업·재분석 자유 |

### Anti-Features (Commonly Requested, Often Problematic)

기성 도구에는 있지만 **이 1인용 도구에서는 일부러 안 만들 것들.** 사용자 본인의 PROJECT.md와 도구 정체성에 명시적으로 반함.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| 다중 사용자 / 인증 / 결제 | SaaS화 시 수익화 가능 | 1인용 로컬 도구 정체성 파괴, 운영 부담 폭증 | 본인 채널 전용 — 추후 수요 검증되면 별도 프로젝트 |
| 콘텐츠 자동 생성 (제목·태그·스크립트 LLM) | VidIQ Daily Ideas, TubeBuddy AI Title처럼 트렌드 | LLM API 비용·키 관리, MVP 단계에서 데이터 검증을 흐림 | v2 고려 — 데이터가 신뢰 가능해진 후 |
| A/B 테스트 (썸네일/제목) | TubeBuddy 핵심 기능 | 발행 후 도구 — 이 도구는 발행 전 키워드 리서치 단계만 다룸 | YouTube Studio 자체 A/B 테스트 사용 |
| 댓글 LLM 감성·구매의도 분석 | "이 영상 댓글에서 구매 의향 추출" 매력적 | 비용·복잡도 폭증, 댓글 표본 편향 (악플·봇 다수) | v2 고려, 우선 검색·매출 신호로 구매 추정 |
| 쿠팡·11번가·G마켓 등 멀티 커머스 통합 | 더 많은 데이터 = 더 좋은 시드라는 본능 | 사용자가 명시적 제외 — 네이버 생태계로 충분, 멀티 스크래핑 시 차단 리스크 N배 | 네이버플러스 스토어 단일 시드 |
| 모바일 앱 / 반응형 정교화 | 어디서든 보고 싶다는 욕구 | 1인 로컬 도구, 데스크톱 사용 가정. UI 복잡도만 증가 | 가벼운 웹 UI(Streamlit) 데스크톱 우선 |
| 대시보드 공유 / 임베드 / 퍼블릭 링크 | "내 채널 동료에게 보여주고 싶음" | 1인용, 인증·권한·노출 제어 도입 시 보안 책임 발생 | 스크린샷·CSV 수동 공유 |
| 수요/공급 비율 골든존 점수 | 일반 SEO 도구 표준 | 이 도메인은 영상 많을수록 검증된 수요 — 정반대 신호 | 영상 수 양의 가중으로 반대로 사용 |
| 라이프스타일·뷰티·IT 등 멀티 카테고리 시드 | 도구 일반화 시 사용 폭 확대 | 50대 건강 도메인 정밀도 희석, 노이즈 폭증 | 도메인 특화 유지 — 다른 도메인은 별도 인스턴스 |
| 실시간 스트리밍 / 분 단위 갱신 | 트렌드 도구 대세 | 일 단위 변화로 충분 (콘텐츠 기획 주기는 주 1회), 스크래핑 빈도 ↑ = 차단 ↑ | 일 1회 스케줄 |
| 알림 룰 엔진 (조건식 GUI) | 정교한 알림 욕구 | 1인 도구에서 룰 엔진은 과잉 설계 | 코드에 임계값 하드코딩, 필요시 환경변수 |

## Feature Dependencies

```
[네이버 베스트 스크래핑 (시드 발굴)]
    └──feeds──> [일일 top 20 스냅샷 누적]
                    └──feeds──> [4주 상승률·가속도 스코어링]
                    │               └──feeds──> [키워드 리스트 뷰 + 정렬]
                    │                               └──triggers──> [수동 픽 → 유튜브 검증]
                    │                                                   └──displays──> [상세 뷰: 영상 리스트]
                    └──enables──> [시즌성 보정 (작년 데이터 누적 후)]

[베스트 페이지 노출 상품 추적]
    └──feeds──> [리뷰수 증가율 스냅샷]
                    └──feeds──> [인위 트래픽 감지 플래그]
                                    └──annotates──> [키워드 리스트 뷰]

[pytrends 일일 수집] ──feeds──> [12주 추세 차트]
                                    └──displays──> [상세 뷰]

[YouTube Data API v3] ──feeds──> [상위 영상 리스트 + 채널 메트릭]
                                    └──cached 24h──> [상세 뷰]

[주간 리포트] ──reads──> [키워드 리스트 + 스코어링 결과]
```

### Dependency Notes

- **시드 발굴이 모든 것의 뿌리:** 네이버 스크래핑 실패 시 신규 키워드 0개 — fallback(마지막 성공 데이터 + 알림)이 critical path
- **시즈널 보정은 데이터 누적이 선결조건:** v1 출시 시점에는 작년 데이터 0 → 단순 4주 상승률만 사용, 1년 후 자동 활성화 (또는 동일 카테고리 과거 데이터 부트스트랩)
- **유튜브 API는 수동 트리거에만 의존:** 자동 발굴 경로에 들어가면 쿼터 폭발 — 의존성 방향이 "사용자 액션 → API"로 단방향이어야 함
- **리뷰수 추적은 상품 단위 식별 필요:** 키워드 단위가 아니라 베스트 페이지의 상품ID/이름을 별도 추적 — 독립 데이터 모델
- **스코어링과 라벨링(시즈널/신규)은 같은 시계열 데이터에서 파생:** 같은 phase에서 함께 구현 권장

## MVP Definition

### Launch With (v1) — 본인이 다음 영상 키워드 결정에 실제로 쓸 수 있는 최소 단위

- [ ] **네이버플러스 스토어 베스트 페이지 일일 스크래핑 (50대 + 다이어트식품, top 20)** — 시드 없으면 도구 자체가 무의미
- [ ] **일자별 top 20 스냅샷 CSV/JSON 누적** — 시계열 분석의 원천
- [ ] **pytrends 자동 수집 (한국, 12주)** — 검색 추세 검증 채널
- [ ] **4주 상승률 + 가속도 스코어링 (시즌성 보정 제외)** — 핵심 차별 로직, 시즌성은 데이터 누적 후
- [ ] **키워드 리스트 뷰 (점수 정렬·필터)** — Streamlit `st.dataframe`
- [ ] **상세 뷰: 12주 추세 차트 + 베스트 페이지 직링** — 핵심 컨텍스트
- [ ] **수동 픽 → 유튜브 상위 10개 영상 리스트 (조회수·구독자·업로드일)** — YouTube API v3, 24h 캐싱
- [ ] **데이터 갱신 시각·실패 알림** — 신뢰성 위생

### Add After Validation (v1.x) — 본인이 매주 사용 시작하면 곧바로 필요해질 것들

- [ ] **리뷰수 증가율 추적 + 인위 트래픽 플래그** — 핵심 차별점이지만 상품 단위 데이터 모델 추가 필요. v1 검증 후 우선 추가
- [ ] **시즌성 보정 (작년 동기 비교, 시즈널 vs 신규 라벨)** — 작년 데이터 누적 1년 후 자동 활성화
- [ ] **주간 리포트 푸시 (이메일 1택)** — 매일 안 열어도 푸시로 받음
- [ ] **연관 키워드 자동완성 (네이버/유튜브 자동완성 스크래핑)** — 시드 가지치기

### Future Consideration (v2+)

- [ ] **콘텐츠 앵글 LLM 제안** — PROJECT.md에 v2 명시. 데이터 검증 신뢰가 쌓인 후
- [ ] **유튜브 댓글 구매의도 LLM 분석** — 비용·복잡도 vs 효용 불확실
- [ ] **카테고리 확장 (50대 남성 영양제, 다른 연령대)** — 50대 여성 시드 검증 후
- [ ] **노션/슬랙 통합** — 이메일로 충분하면 영구 보류 가능

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| 네이버 베스트 스크래핑 (Playwright) | HIGH | HIGH | P1 |
| 일자별 top 20 스냅샷 누적 | HIGH | LOW | P1 |
| pytrends 추세 수집 | HIGH | LOW | P1 |
| 4주 상승률 + 가속도 스코어링 | HIGH | MEDIUM | P1 |
| 키워드 리스트 뷰 (Streamlit) | HIGH | LOW | P1 |
| 상세 뷰 + 12주 차트 + 베스트 링크 | HIGH | LOW | P1 |
| 유튜브 상위 영상 리스트 (수동 트리거) | HIGH | MEDIUM | P1 |
| 데이터 갱신 시각·실패 알림 | MEDIUM | LOW | P1 |
| 리뷰수 증가율 + 인위 트래픽 플래그 | HIGH | HIGH | P2 |
| 시즌성 보정 (작년 동기 비교) | HIGH | MEDIUM | P2 (데이터 누적 후) |
| 주간 이메일 리포트 | MEDIUM | MEDIUM | P2 |
| 연관 키워드 자동완성 | MEDIUM | MEDIUM | P2 |
| CSV 내보내기 | MEDIUM | LOW | P2 |
| 콘텐츠 앵글 LLM 제안 | MEDIUM | HIGH | P3 |
| 댓글 LLM 분석 | LOW | HIGH | P3 |
| 카테고리 확장 | MEDIUM | MEDIUM | P3 |

**Priority key:**
- P1: v1 출시 필수 — 빠지면 도구 자체가 동작 안 함
- P2: v1 출시 직후 추가 — 도구를 매주 쓰기 시작하면 곧 필요
- P3: 향후 검토 — MVP 검증 후

## Competitor Feature Analysis

| Feature | VidIQ / TubeBuddy | 블랙키위 | Glimpse / Exploding Topics | Our Approach |
|---------|-------------------|----------|---------------------------|--------------|
| 키워드 검색량 | 유튜브 자체 추정치 | 네이버 월간 검색량 (정확도 강점) | Google 절대값 + 성장률 | pytrends 정규화 0~100 (절대값 없음, 명시) |
| 트렌드 차트 | 채널·영상 단위 중심 | 월별 12개월 | 일·주·월 다층, 시즌성 분리 | 일·주 12주, 시즌성은 v1.x |
| 경쟁도 | 영상 수 + 점수 (낮을수록 좋음) | 콘텐츠 포화 지수 | 카테고리 상대 순위 | 영상 수 (높을수록 좋음, 도메인 특화) |
| 시드 발굴 | 유튜브 자동완성·관련 검색 | 사용자 입력 시드 | 자체 트렌드 DB | 네이버플러스 스토어 베스트 (도메인·연령 특화, 유일) |
| 구매전환 신호 | 없음 | 없음 | 부분적 (검색→구매 의도) | 리뷰수 증가율 + 베스트 노출 (유일) |
| 인위 트래픽 감지 | 없음 | 없음 | 없음 | 리뷰수 증가율 이상 탐지 (유일) |
| 시즈널 vs 신규 분리 | 없음 | 없음 | 있음 (Glimpse, 미국 데이터) | 한국·도메인 특화로 작년 동기 비교 |
| 데이터 소유 | SaaS — 사용자 못 가짐 | SaaS — 사용자 못 가짐 | SaaS — 사용자 못 가짐 | 로컬 파일, 사용자가 raw 데이터 100% 소유 |
| 가격 | 월 $7~99 | 무료/유료 혼합 | $39~ /월 | 0원 (API 무료 한도 내) |

## Sources

- [VidIQ vs TubeBuddy 2026 비교 (LinoDash)](https://linodash.com/vidiq-vs-tubebuddy/)
- [TubeBuddy 공식 비교](https://www.tubebuddy.com/blog/tubebuddy-vs-vidiq/)
- [VidIQ vs TubeBuddy SEO 키워드 리서치 (questiondb.io)](https://questiondb.io/learn/vidiq-vs-tubebuddy/)
- [Glimpse 공식 (메인 기능)](https://meetglimpse.com/)
- [Glimpse vs Exploding Topics 비교 (Guerric)](https://guerric.co.uk/exploding-topics-vs-glimpse/)
- [Glimpse 리뷰 (Andrew Marketing)](https://andrew.marketing/meet-glimpse/)
- [블랙키위 공식](https://blackkiwi.net/)
- [키워드사운드 공식](https://keywordsound.com/)
- [한국 키워드 분석 도구 비교 (브런치)](https://brunch.co.kr/@hiary-megan/38)
- [블랙키위 200% 활용법 (Popomon)](https://popomon.com/community/detail?idx=75)
- [네이버 키워드 검색량 조회 방법 (ampm.co.kr)](https://home.ampm.co.kr/ae-soyoung2569/insight/9242)
- [Exploding Topics 대안 비교 (SearchAtlas)](https://searchatlas.com/blog/exploding-topics-alternatives/)

---
*Feature research for: YouTube 구매전환 키워드 헌터 (50대 건강기능식품 도메인)*
*Researched: 2026-05-10*
