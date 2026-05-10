# Requirements: YouTube 구매전환 키워드 헌터

**Defined:** 2026-05-10
**Core Value:** 구매 전환이 따라오는 신흥 트렌드 키워드를, 콘텐츠를 만들기 전에 미리 검증할 수 있어야 한다.

## v1 Requirements

### Discover (시드 발굴 — 매일 자동)

- [ ] **DISC-01**: 시스템이 매일 자동으로 네이버 스마트스토어 베스트 키워드 페이지(50대 이상, 식품>다이어트식품)에서 top 20 키워드를 스크래핑한다
- [ ] **DISC-02**: 시스템이 매일 자동으로 네이버 데이터랩 쇼핑인사이트(50대+ 인기검색어, 식품>건강식품)에서 인기 키워드를 스크래핑한다
- [ ] **DISC-03**: 시스템이 매일 자동으로 네이버 데이터랩 쇼핑인사이트(50대+ 인기검색어, 식품>다이어트식품)에서 인기 키워드를 스크래핑한다
- [ ] **DISC-04**: 시스템이 한 시드 소스 실패 시 다른 소스 결과만으로 부분 성공(status=partial)을 기록하고, 사용자에게 실패 원인을 표시한다
- [ ] **DISC-05**: 시스템이 수집한 키워드를 NFC 정규화하여 동일 키워드의 분산 저장을 방지한다

### Trend (추세 자동 수집)

- [ ] **TREND-01**: 시스템이 발굴된 시드 키워드들의 구글 트렌드 추세(한국 지역, 12주 윈도우)를 매일 자동으로 갱신한다
- [ ] **TREND-02**: 시스템이 pytrends 비교 윈도우 5개 한도와 앵커 키워드를 적용해 트렌드 점수를 정규화한다

### Signal (구매 신호 수집 — 매일 자동)

- [ ] **SIGNAL-01**: 시스템이 네이버 베스트에 노출된 상품의 리뷰수를 매일 기록하고, 일/주 단위 증가율을 계산한다
- [ ] **SIGNAL-02**: 시스템이 비정상적 리뷰수 급증 패턴(인위 트래픽 의심)을 라벨로 표시한다 (자동 필터링은 하지 않음)

### Validate (수동 트리거 검증)

- [ ] **VAL-01**: 사용자가 키워드 리스트에서 픽한 키워드에 대해 버튼 클릭으로 YouTube Data API v3를 호출해 상위 영상을 가져온다
- [ ] **VAL-02**: 시스템이 영상 메타에 채널명·구독자수·조회수·업로드일을 포함한다
- [ ] **VAL-03**: 시스템이 search.list 결과를 24시간 캐싱하고, 동일 키워드 재호출 시 캐시를 사용한다
- [ ] **VAL-04**: 시스템이 일일 YouTube API 쿼터 사용량을 누적 표시하고, 8,000 유닛 도달 시 추가 호출을 차단한다

### Score (스코어링·추천)

- [ ] **SCORE-01**: 시스템이 각 키워드에 대해 4주 상승률(7일 이동평균 기반 1차 미분) 점수를 계산한다
- [ ] **SCORE-02**: 시스템이 데이터 8주 누적 후 가속도(2차 미분) 점수를 추가로 계산한다 (그 전까지는 비활성)
- [ ] **SCORE-03**: 시스템이 평균 트렌드 점수가 임계값 미만(< 30)인 키워드를 "노이즈" 라벨로 표시한다
- [ ] **SCORE-04**: 시스템이 영상 수를 양의 신호로 가중하여 종합 추천 점수를 산출한다 (이 도메인 특수)
- [ ] **SCORE-05**: 시스템이 주 1회 자동으로 키워드를 재평가하고 "이번 주 추천 TOP N" 리스트를 생성한다
- [ ] **SCORE-06**: 시즌성 보정 모듈은 코드에 존재하되 ENABLE_SEASONALITY=False로 비활성, 1년 데이터 누적 후 활성화 가능

### UI (Streamlit 웹 대시보드)

- [ ] **UI-01**: 사용자가 로컬 웹에서 키워드 리스트를 정렬·필터·점수 컬럼과 함께 본다
- [ ] **UI-02**: 사용자가 키워드 행을 클릭해 12주 시계열 추세 차트(Plotly)를 본다
- [ ] **UI-03**: 사용자가 상세 뷰에서 유튜브 상위 10개 영상 리스트(채널·구독자수·조회수·업로드일)를 본다
- [ ] **UI-04**: 사용자가 상세 뷰에서 해당 키워드의 네이버 베스트 페이지 직링크를 클릭해 새 탭으로 연다
- [ ] **UI-05**: 사용자가 키워드 리스트와 시계열 데이터를 CSV로 내보낸다
- [ ] **UI-06**: 사용자가 마지막 데이터 갱신 시각과 각 collector의 status(success/partial/failed)를 본다
- [ ] **UI-07**: 사용자가 "이번 주 추천 TOP N" 화면에서 추천 순위와 점수 분해(상승률·가속도·영상수 가중)를 본다
- [ ] **UI-08**: 시스템이 인위 트래픽 의심 키워드와 노이즈 키워드를 라벨로 함께 표시한다 (필터링은 사용자 선택)

### Infra (인프라·운영)

- [ ] **INFRA-01**: 시스템이 일일 스냅샷을 `data/snapshots/<source>/YYYY-MM-DD.csv`로, 시계열을 `data/trends/<keyword>.csv` long-format으로 저장한다
- [ ] **INFRA-02**: 시스템이 모든 collector에 success/partial/failed 3-state status를 기록한다
- [ ] **INFRA-03**: 시스템이 네이버 공식 검색 API 키 없이 동작한다 (스크래핑 중심)
- [ ] **INFRA-04**: 시스템이 매일 자동 수집을 launchd 또는 APScheduler로 실행한다
- [ ] **INFRA-05**: 시스템이 모든 외부 호출에 retry/cache/rate_limit 데코레이터를 적용한다
- [ ] **INFRA-06**: Streamlit 앱이 127.0.0.1에 바인드된다 (외부 노출 금지)

## v1.x Requirements

### Reporting (주간 푸시 리포트)

- **REPORT-01**: 시스템이 주 1회 추천 TOP N 리포트를 이메일/노션/슬랙 중 1택으로 푸시한다

### Score Activation

- **SCORE-07**: 시스템이 데이터 1년 누적 후 시즌성 보정(작년 동기 대비)을 자동 활성화한다

## v2 Requirements

### LLM 보강

- **LLM-01**: 시스템이 픽한 키워드에 대해 GPT/Claude로 콘텐츠 앵글을 자동 제안한다
- **LLM-02**: 시스템이 유튜브 댓글의 구매의도를 LLM으로 분석한다

### 카테고리 확장

- **EXP-01**: 시스템이 식품 외 다른 카테고리(뷰티·생활·IT 등)로 시드 소스를 확장한다

## Out of Scope

| Feature | Reason |
|---------|--------|
| 쿠팡·11번가 등 커머스 랭킹 | 사용자가 명시적 제외 — 네이버 생태계로 충분히 검증 가능 |
| 다중 사용자 / SaaS 제공 | 1인용 로컬 도구로 한정 — 인증·결제·운영 부담 회피 |
| 모바일 앱 | 로컬 맥북 + 웹 UI로 충분 |
| "수요/공급" 골든존 스코어링 (영상 적은 키워드) | 이 도메인은 영상 많은 키워드가 오히려 검증된 수요·전환 신호 |
| 어뷰징 자동 필터링 (자동 제외) | False negative 위험 — 라벨링만 하고 사용자가 판단 |
| SQLite/SQLAlchemy/FastAPI 등 | Over-engineering 회피 — 텍스트 파일 + Streamlit으로 충분 |
| YouTube 자동 매일 호출 | 쿼터 폭발 위험 — 수동 트리거만 허용 |

## Traceability

> Note: Phase 0은 SPOF de-risking 스파이크(반나절)로 v1 REQ-ID 직접 매핑이 없다. DISC-01의 실제 구현은 Phase 1에서 수행되지만 Phase 0의 셀렉터/엔드포인트 발견 결과에 의존한다.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DISC-01 | Phase 1 | Pending |
| DISC-02 | Phase 2 | Pending |
| DISC-03 | Phase 2 | Pending |
| DISC-04 | Phase 1 | Pending |
| DISC-05 | Phase 1 | Pending |
| TREND-01 | Phase 3 | Pending |
| TREND-02 | Phase 3 | Pending |
| SIGNAL-01 | Phase 4 | Pending |
| SIGNAL-02 | Phase 4 | Pending |
| VAL-01 | Phase 5 | Pending |
| VAL-02 | Phase 5 | Pending |
| VAL-03 | Phase 5 | Pending |
| VAL-04 | Phase 5 | Pending |
| SCORE-01 | Phase 3 | Pending |
| SCORE-02 | Phase 3 | Pending |
| SCORE-03 | Phase 3 | Pending |
| SCORE-04 | Phase 4 | Pending |
| SCORE-05 | Phase 4 | Pending |
| SCORE-06 | Phase 3 | Pending |
| UI-01 | Phase 1 | Pending |
| UI-02 | Phase 3 | Pending |
| UI-03 | Phase 5 | Pending |
| UI-04 | Phase 5 | Pending |
| UI-05 | Phase 2 | Pending |
| UI-06 | Phase 1 | Pending |
| UI-07 | Phase 4 | Pending |
| UI-08 | Phase 4 | Pending |
| INFRA-01 | Phase 1 | Pending |
| INFRA-02 | Phase 1 | Pending |
| INFRA-03 | Phase 1 | Pending |
| INFRA-04 | Phase 6 | Pending |
| INFRA-05 | Phase 2 | Pending |
| INFRA-06 | Phase 1 | Pending |
| REPORT-01 | (v1.x — deferred) | Deferred |
| SCORE-07 | (v1.x — deferred) | Deferred |
| LLM-01 | (v2 — deferred) | Deferred |
| LLM-02 | (v2 — deferred) | Deferred |
| EXP-01 | (v2 — deferred) | Deferred |

**Coverage:**
- v1 requirements: 38 total
- Mapped to phases: 38 ✓
- Unmapped: 0
- Phase 0: 0 v1 REQ-IDs (de-risking 스파이크)

**Phase distribution:**
- Phase 0: 0 requirements (SPOF 사전 검증 스파이크 — DISC-01 구현이 이 결과에 의존)
- Phase 1: 9 requirements (DISC-01, DISC-04, DISC-05, INFRA-01, INFRA-02, INFRA-03, INFRA-06, UI-01, UI-06)
- Phase 2: 4 requirements (DISC-02, DISC-03, INFRA-05, UI-05)
- Phase 3: 7 requirements (TREND-01, TREND-02, SCORE-01, SCORE-02, SCORE-03, SCORE-06, UI-02)
- Phase 4: 6 requirements (SIGNAL-01, SIGNAL-02, SCORE-04, SCORE-05, UI-07, UI-08)
- Phase 5: 6 requirements (VAL-01, VAL-02, VAL-03, VAL-04, UI-03, UI-04)
- Phase 6: 1 requirement (INFRA-04)

---
*Requirements defined: 2026-05-10*
*Last updated: 2026-05-10 — Phase 0 추가에 따른 traceability 노트 갱신 (REQ-ID 매핑은 변경 없음)*
