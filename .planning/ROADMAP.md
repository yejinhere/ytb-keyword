# Roadmap: YouTube 구매전환 키워드 헌터

**Created:** 2026-05-10
**Last revised:** 2026-05-10 (재구조화: Phase 0 SPOF 사전 검증 추가, 7-phase 구조)
**Granularity:** standard
**Project Mode:** mvp (Vertical MVP — 각 Phase는 가능한 한 end-to-end 슬라이스)
**Core Value:** 구매 전환이 따라오는 신흥 트렌드 키워드를, 콘텐츠를 만들기 전에 미리 검증할 수 있어야 한다.

## Phases

- [ ] **Phase 0: SPOF 사전 검증 (반나절)** - 네이버 베스트 raw 데이터 1회 수집 성공 — 막히면 전체 계획 재설계
- [ ] **Phase 1: 스캐폴딩 + 파싱 + Streamlit 슬라이스** - "오늘의 네이버 top 20"이 화면에 뜬다 (end-to-end 첫 슬라이스)
- [ ] **Phase 2: 데이터랩 시드 확장 + 캐시** - 3개 시드 통합 + 디스크 캐시 + 통합 CSV
- [ ] **Phase 3: 구글 트렌드 + 스코어링 인터페이스 확정** - 트렌드 신호 추가 + 점수 계산 규약 동결
- [ ] **Phase 4: 리뷰수 신호 + 종합 추천 + 휴리스틱 라벨** - "이번 주 추천 TOP N" + 의심 트래픽 플래그
- [⏭] **Phase 5: YouTube 수동 검증 + 상세 뷰** - DEFERRED to v1.x (사용자 결정 2026-05-10)
- [ ] **Phase 6: 자동화 통합** - launchd로 매일 자동 실행

## Phase Details

### Phase 0: SPOF 사전 검증 (반나절)
**Goal:** 네이버 베스트 raw 데이터 1회 수집 성공
**Mode:** mvp
**Depends on:** Nothing (first phase, half-day spike)
**Requirements:** (없음 — 이 phase는 v1 REQ-ID에 직접 매핑되지 않는 de-risking 스파이크. DISC-01의 실제 구현은 Phase 1에서 수행되며, Phase 0의 셀렉터/엔드포인트 발견 결과에 의존한다. v1 REQ는 변경되지 않음)
**Risk:** HIGH — 이게 막히면 전체 계획 재설계
**Scope:**
  - 셀렉터/엔드포인트 식별 (DevTools Network 분석)
  - raw HTML/JSON 파일로 저장 (파싱은 나중)
**Success Criteria** (what must be TRUE):
  1. 사용자가 DevTools Network 분석으로 네이버 베스트의 셀렉터 또는 XHR 엔드포인트를 식별한 노트가 남는다
  2. raw HTML 또는 JSON 응답이 디스크에 1개 이상 파일로 저장되어 있다
  3. 저장된 raw 파일을 열어보면 top 20 키워드 텍스트가 실제로 들어있는 것을 육안으로 확인할 수 있다
**Plans:** 1 plan
  - [ ] 00-01-PLAN.md — uv+Playwright 환경 부트스트랩 + 4개 캠브 raw 수집 스파이크 + FINDINGS.md

### Phase 1: 스캐폴딩 + 파싱 + Streamlit 슬라이스
**Goal:** "오늘의 네이버 top 20"이 화면에 뜬다
**Mode:** mvp
**Depends on:** Phase 0 (Phase 0의 셀렉터/엔드포인트 발견 결과를 사용해 DISC-01 구현)
**Requirements:** DISC-01, DISC-04, DISC-05, INFRA-01, INFRA-02, INFRA-03, INFRA-06, UI-01, UI-06
**Risk:** MED
**Scope:**
  - 프로젝트 구조 (`src/`, `data/raw`, `data/processed`)
  - Phase 0 raw → 파싱 → DataFrame
  - tenacity 기반 retry (3회, exponential backoff)
  - raw 응답 파일 보존 (`data/raw/naver/YYYY-MM-DD.json`)
  - 일별 CSV 누적 저장 (`data/processed/naver_daily.csv`)
  - Streamlit 리스트 뷰 (날짜 선택 + top 20 테이블)
  - 로깅 (수집 시각, 건수, 실패 사유)
**Success Criteria** (what must be TRUE):
  1. `streamlit run`을 실행하면 오늘 수집된 네이버 top 20 키워드가 127.0.0.1 화면에 뜬다
  2. 사용자가 날짜 선택 위젯으로 어제 데이터를 고르면 어제의 top 20이 동일 화면에 표시된다
  3. raw 응답이 `data/raw/naver/YYYY-MM-DD.json`에 보존되고 일별 누적 CSV가 `data/processed/naver_daily.csv`에 쌓인다
  4. 네이버 호출 실패 시 tenacity가 3회 재시도하고, 최종 실패 시 collector status=failed가 UI에 표시된다 (빈 데이터를 0으로 새지 않음)
  5. "오메가3"와 "오메가 3"가 NFC canonical key로 합쳐져 한 행으로 나타난다
**Plans:** TBD
**UI hint:** yes

### Phase 2: 데이터랩 시드 확장 + 캐시
**Goal:** 3개 시드 통합 + 디스크 캐시 + 통합 CSV
**Mode:** mvp
**Depends on:** Phase 1
**Requirements:** DISC-02, DISC-03, INFRA-05, UI-05
**Risk:** MED
**Scope:**
  - 데이터랩 쇼핑인사이트 수집기 2개 추가 (50대+ 건강식품, 50대+ 다이어트식품)
  - requests-cache 또는 자체 파일 캐시 (TTL 6h)
  - 시드별 raw 보존 + 통합 스키마로 정규화
  - 소스별 수집 상태 대시보드 (성공/실패/건수)
**Success Criteria** (what must be TRUE):
  1. 3개 시드 소스(네이버 베스트 + 데이터랩 건강식품 + 데이터랩 다이어트식품)가 같은 스키마로 합쳐진 통합 CSV가 생성된다
  2. 동일 호출이 6시간 내 반복되면 디스크 캐시 히트로 외부 호출이 발생하지 않는다
  3. 한 시드가 실패해도 나머지 두 소스의 키워드는 정상 노출되고 실패 소스만 status=partial/failed로 대시보드에 표시된다
  4. 사용자가 키워드 리스트를 CSV로 다운로드한다
**Plans:** TBD
**UI hint:** yes

### Phase 3: 구글 트렌드 + 스코어링 인터페이스 확정
**Goal:** 트렌드 신호 추가 + 점수 계산 규약 동결
**Mode:** mvp
**Depends on:** Phase 2
**Requirements:** TREND-01, TREND-02, SCORE-01, SCORE-02, SCORE-03, SCORE-06, UI-02
**Risk:** HIGH (pytrends 불안정 + 정규화 자체가 분석 결정)
**Scope:**
  - pytrends 수집 (배치 단위, 429 백오프)
  - 정규화 전략 결정: 순위 기반 vs 정규화 점수 (문서화)
  - 12주 시계열 차트 (Streamlit + Plotly)
  - 스코어 컬럼 스키마 확정 (source, raw_score, normalized_score)
  - 가중치 설정 파일화 (`config.yaml`)
  - pytrends 실패 시 fallback (해당 신호 제외하고 진행)
  - 단위 테스트: 점수 합산 로직
**Success Criteria** (what must be TRUE):
  1. 키워드별 종합 점수가 계산되고, `config.yaml`의 가중치를 바꾸면 순위가 바뀐다
  2. 키워드 행을 클릭하면 12주 구글 트렌드 시계열 Plotly 차트가 나타난다
  3. 4주 상승률(7일 이동평균 1차 미분) 점수가 표에 표시되고, 8주 누적 후에만 가속도(2차 미분) 점수가 활성화된다
  4. 평균 트렌드 점수 < 30인 키워드는 "노이즈" 라벨로 표시되고 시즌성 보정은 ENABLE_SEASONALITY=False로 비활성 상태임이 코드와 UI에서 확인된다
  5. pytrends 호출 실패 시 해당 신호만 제외되고 나머지 점수 계산은 정상 진행되며 단위 테스트가 점수 합산 로직을 검증한다
**Plans:** TBD
**UI hint:** yes

### Phase 4: 리뷰수 신호 + 종합 추천 + 휴리스틱 라벨
**Goal:** "이번 주 추천 TOP N" + 의심 트래픽 플래그
**Mode:** mvp
**Depends on:** Phase 3
**Requirements:** SIGNAL-01, SIGNAL-02, SCORE-04, SCORE-05, UI-07, UI-08
**Risk:** MED (정답 라벨 없음, 휴리스틱 한계 명시)
**Scope:**
  - 리뷰수 수집 (top 키워드 한정)
  - Phase 3 스코어에 리뷰 신호 통합
  - 휴리스틱 어뷰징 룰 (예: 검색량 급등 + 리뷰수 정체)
  - 임계값을 config로 분리 (튜닝 가능)
  - "추천 TOP N" 뷰 + 의심 플래그 표시
  - 며칠치 데이터로 임계값 sanity check
**Success Criteria** (what must be TRUE):
  1. 사용자가 본인의 직관과 맞는지 봤을 때 "이번 주 추천 TOP N" 리스트가 어긋나지 않는다
  2. 리뷰수가 top 키워드에 대해 매일 자동 기록되고 일/주 증가율이 계산된다
  3. 휴리스틱 룰에 걸린 키워드는 "인위 트래픽 의심" 라벨로 표시되며 자동 필터링되지 않는다
  4. 영상 수가 양의 가중으로 합산된 종합 추천 점수가 산출되고, 추천 화면에서 점수 분해(상승률/가속도/영상수 가중)가 보인다
  5. 어뷰징 임계값이 `config`에 분리되어 사용자가 값 변경으로 라벨링 결과를 튜닝할 수 있다
**Plans:** TBD
**UI hint:** yes

### Phase 5: YouTube 수동 검증 + 상세 뷰
**Goal:** 픽한 키워드 → 영상 리스트 + 쿼터 가드
**Mode:** mvp
**Depends on:** Phase 4
**Requirements:** VAL-01, VAL-02, VAL-03, VAL-04, UI-03, UI-04
**Risk:** MED (쿼터)
**Scope:**
  - YouTube Data API 연결 (`search.list`)
  - 일일 쿼터 카운터 (첫 호출부터 적용)
  - 쿼터 8,000 유닛 도달 시 호출 차단
  - 키워드 클릭 → 상세 뷰 (영상 + 채널 + 조회수 + 업로드일)
  - 호출 결과 캐시 (24시간, 같은 키워드 재호출 방지)
  - 수동 트리거 버튼 (자동 호출 금지)
**Success Criteria** (what must be TRUE):
  1. 추천 키워드를 클릭하면 상세 뷰에서 관련 영상 10개가 채널명·구독자수·조회수·업로드일과 함께 뜬다
  2. UI 쿼터 표시기가 일일 누적 사용량을 보여주고 8,000 유닛 도달 시 추가 호출이 차단된다
  3. 동일 키워드를 24시간 내 재호출하면 캐시 히트로 즉시 반환되고 추가 쿼터를 소비하지 않는다
  4. 상세 뷰에서 해당 키워드의 네이버 베스트 페이지 링크 클릭 시 새 탭으로 열린다
  5. YouTube 검증은 사용자 수동 트리거 버튼으로만 호출되며 자동 스케줄러에 절대 묶이지 않는다
**Plans:** TBD
**UI hint:** yes

### Phase 6: 자동화 통합
**Goal:** launchd로 매일 자동 실행
**Mode:** mvp
**Depends on:** Phase 5
**Requirements:** INFRA-04
**Risk:** LOW
**Scope:**
  - 수집 파이프라인 CLI화 (`python -m collect`)
  - launchd plist + 로그 경로 설정
  - 실패 알림 (로컬 알림 또는 파일 플래그)
**Success Criteria** (what must be TRUE):
  1. 컴퓨터를 켜둔 상태에서 다음날이 되면 데이터가 자동으로 새로 들어와 있다
  2. `python -m collect` CLI 한 줄로 전체 수집 파이프라인이 실행된다
  3. 자동 잡 실패 시 로그가 지정 경로에 redirect되고 실패 알림(로컬 알림 또는 파일 플래그)이 남는다
  4. YouTube 호출은 자동 잡에 포함되지 않고 수동 트리거로만 유지된다
**Plans:** TBD

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 0. SPOF 사전 검증 (반나절) | 0/1 | Planned | - |
| 1. 스캐폴딩 + 파싱 + Streamlit 슬라이스 | 0/0 | Not started | - |
| 2. 데이터랩 시드 확장 + 캐시 | 0/0 | Not started | - |
| 3. 구글 트렌드 + 스코어링 인터페이스 확정 | 0/0 | Not started | - |
| 4. 리뷰수 신호 + 종합 추천 + 휴리스틱 라벨 | 0/0 | Not started | - |
| 5. YouTube 수동 검증 + 상세 뷰 | 0/0 | Not started | - |
| 6. 자동화 통합 | 0/0 | Not started | - |

## Coverage

- v1 requirements: 38 total, 38 mapped ✓ (Phase 0은 de-risking 스파이크로 v1 REQ-ID 직접 매핑 없음)
- v1.x deferred: REPORT-01, SCORE-07 (future milestone)
- v2 deferred: LLM-01, LLM-02, EXP-01

---
*Roadmap created: 2026-05-10*
*Revised: 2026-05-10 — Phase 0 SPOF 사전 검증 추가, 7-phase 구조로 재편*
