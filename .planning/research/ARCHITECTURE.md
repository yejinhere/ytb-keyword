# Architecture Research

**Domain:** 로컬 1인용 데이터 파이프라인 (스크래퍼 + 시계열 분석 + 웹 대시보드)
**Researched:** 2026-05-10
**Confidence:** HIGH (도메인의 표준 패턴들이 잘 알려져 있음)

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                  Presentation Layer (Streamlit)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐    │
│  │ Keyword List │  │ Detail View  │  │ Manual Trigger Btn   │    │
│  │   + Score    │  │ (charts/yt)  │  │ (YouTube 검증 호출)  │    │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘    │
│         │                  │                     │                │
├─────────┼──────────────────┼─────────────────────┼────────────────┤
│         ▼                  ▼                     ▼                │
│              Service Layer (도메인 로직, pure functions)          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────────┐  │
│  │ Scoring Service │  │ Validate Service│  │ Report Service   │  │
│  │ (1차/2차 미분,  │  │ (YouTube 검증   │  │ (주간 푸시)      │  │
│  │  시즌성 보정)   │  │  오케스트레이션)│  │                  │  │
│  └────────┬────────┘  └────────┬────────┘  └────────┬─────────┘  │
│           │                    │                    │             │
├───────────┼────────────────────┼────────────────────┼─────────────┤
│           ▼                    ▼                    ▼             │
│              Storage Layer (Repository 추상화)                    │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │  KeywordRepo / TrendRepo / YouTubeRepo / SnapshotRepo    │    │
│  │  (CSV/JSON 텍스트 파일 read/write 캡슐화)                │    │
│  └────────────────────────┬─────────────────────────────────┘    │
├───────────────────────────┼──────────────────────────────────────┤
│                           ▼                                       │
│              Collector Layer (외부 I/O, 어댑터 패턴)              │
│  ┌────────────────┐  ┌────────────────┐  ┌──────────────────┐    │
│  │ NaverScraper   │  │ TrendsClient   │  │ YouTubeClient    │    │
│  │ (Playwright)   │  │ (pytrends)     │  │ (Data API v3)    │    │
│  └────────┬───────┘  └────────┬───────┘  └────────┬─────────┘    │
│           ▼                   ▼                   ▼               │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │  Common: @retry / @cache / @rate_limit 데코레이터        │    │
│  └──────────────────────────────────────────────────────────┘    │
├───────────────────────────────────────────────────────────────────┤
│              Scheduler (cron / launchd / APScheduler)             │
│              매일 자동: 네이버 시드 + Trends 추세                 │
└───────────────────────────────────────────────────────────────────┘

           data/  (텍스트 파일 시계열 저장소)
           ├── snapshots/naver/YYYY-MM-DD.csv
           ├── trends/<keyword_slug>.csv
           ├── youtube/<keyword_slug>/YYYY-MM-DD.json
           └── scores/YYYY-MM-DD.csv
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| **Collector** | 외부 소스에서 raw 데이터 가져오기 (오직 I/O). 도메인 로직 없음 | `naver_scraper.py` (Playwright), `trends_client.py` (pytrends), `youtube_client.py` (google-api-python-client) |
| **Storage / Repository** | 텍스트 파일 read/write 캡슐화. 스키마·경로 규칙 보유 | `repositories/` 모듈, pandas DataFrame I/O |
| **Scoring (Service)** | 시계열 → 점수. pure function, 외부 I/O 없음 | `scoring.py` — numpy/pandas로 1차/2차 미분, 시즌성 비교 |
| **Service (오케스트레이션)** | Collector + Repo + Scoring 묶어 use case 실행 | `services/seed_discovery.py`, `services/validate_keyword.py` |
| **Presentation (UI)** | Streamlit 페이지. Service 호출만, 직접 collector 호출 금지 | `app.py` + `pages/` |
| **Scheduler** | 자동 트리거 (매일 시드+트렌드). 수동은 UI 버튼 | macOS `launchd` plist 또는 `APScheduler` 백그라운드 |

## Recommended Project Structure

```
youtube-keyword-hunter/
├── app.py                          # Streamlit 엔트리
├── pyproject.toml                  # uv/poetry 관리
├── data/                           # 텍스트 파일 시계열 저장 (gitignore)
│   ├── snapshots/naver/            # YYYY-MM-DD.csv (top 20 일별 스냅샷)
│   ├── trends/                     # <keyword>.csv (키워드별 long-format 시계열)
│   ├── youtube/                    # <keyword>/YYYY-MM-DD.json (수동 검증 캐시)
│   ├── scores/                     # YYYY-MM-DD.csv (스코어링 결과)
│   └── cache/                      # API 응답 캐시 (TTL 24h)
├── src/
│   ├── collectors/                 # 외부 I/O 어댑터
│   │   ├── naver_scraper.py
│   │   ├── trends_client.py
│   │   ├── youtube_client.py
│   │   └── _common.py              # @retry, @cache, @rate_limit
│   ├── repositories/               # 파일 I/O 추상화
│   │   ├── snapshot_repo.py
│   │   ├── trend_repo.py
│   │   ├── youtube_repo.py
│   │   └── score_repo.py
│   ├── domain/                     # pure 도메인 로직
│   │   ├── scoring.py              # 1차/2차 미분, 시즌성
│   │   └── models.py               # Keyword, Snapshot, TrendPoint dataclass
│   ├── services/                   # use case 오케스트레이션
│   │   ├── seed_discovery.py       # 매일 자동
│   │   ├── trend_refresh.py        # 매일 자동
│   │   ├── validate_keyword.py     # 수동 트리거
│   │   └── weekly_report.py
│   ├── ui/                         # Streamlit 페이지
│   │   ├── pages/
│   │   │   ├── 1_keyword_list.py
│   │   │   └── 2_detail_view.py
│   │   └── components/
│   ├── scheduler/                  # 자동 트리거
│   │   └── jobs.py
│   └── config.py                   # 경로·TTL·임계값
├── scripts/                        # CLI 진입점 (cron이 부르는 것)
│   ├── run_daily_collect.py
│   └── run_score.py
└── tests/
    ├── test_scoring.py             # pure 로직 우선 테스트
    └── test_repositories.py
```

### Structure Rationale

- **collectors / repositories / domain / services / ui 4-layer 분리:** 의존성이 한 방향(UI → services → domain + repositories → collectors)으로만 흐르게 하여 scoring·domain을 외부 변경에 무관하게 유지. 네이버 셀렉터 깨져도 scoring 테스트는 통과.
- **`data/` 최상위 분리:** 텍스트 파일이 코드와 섞이지 않게 — 백업·gitignore·청소 용이.
- **`scripts/`로 cron 진입점 분리:** scheduler가 부르는 CLI 스크립트와 Streamlit 앱이 같은 service 함수를 공유하지만 진입점은 별개. 1개 프로세스 안에 묶지 않음.

## Architectural Patterns

### Pattern 1: Layered + Repository (도메인 vs I/O 분리)

**What:** Collector(외부 I/O)와 Domain(scoring) 사이에 Repository를 끼워 파일 포맷 변경이 도메인 로직에 전파되지 않게 함.
**When to use:** 파일 포맷이 진화할 가능성이 있고(CSV→Parquet 등), scoring 로직을 단위 테스트로 검증하고 싶을 때 — 정확히 이 프로젝트.
**Trade-offs:**
- Pro: scoring을 in-memory DataFrame으로 테스트 가능. 저장 포맷 교체 시 repo만 수정.
- Con: 1인용 도구에 살짝 over-engineering 느낌 — but 시계열 누적될수록 가치 커짐.

**Example:**
```python
# repositories/trend_repo.py
class TrendRepo:
    def load(self, keyword: str) -> pd.DataFrame: ...
    def append(self, keyword: str, points: list[TrendPoint]) -> None: ...

# domain/scoring.py — pure, no I/O
def score_keyword(trend_df: pd.DataFrame, last_year_df: pd.DataFrame | None) -> Score: ...

# services/trend_refresh.py — orchestration
def refresh(keyword: str):
    points = trends_client.fetch(keyword)   # collector
    trend_repo.append(keyword, points)      # repo
    df = trend_repo.load(keyword)
    score = score_keyword(df, ...)          # domain
    score_repo.save(keyword, score)
```

### Pattern 2: 자동 vs 수동 트리거 분기 (Scheduler vs UI Action)

**What:** 두 트리거 경로가 같은 service 함수를 호출하되 entry point만 다름.
- 자동: `cron`/`launchd` → `scripts/run_daily_collect.py` → `services.seed_discovery.run_all()` + `services.trend_refresh.run_for_active_keywords()`
- 수동: Streamlit 버튼 → `services.validate_keyword.run(keyword)` (YouTube API 호출)

**When to use:** 트리거 빈도/비용이 다른 잡들이 섞일 때. YouTube API는 쿼터(10k/day)가 있어 매일 자동 돌리면 안 됨 — 사용자가 픽한 후에만.
**Trade-offs:**
- Pro: UI 죽어도 자동 수집은 계속. cron 죽어도 UI는 마지막 데이터로 보여줌. 결합도 낮음.
- Con: 두 진입점 모두 같은 config·logging 부트스트랩 필요 — `src/config.py`로 통일.

**Example:**
```python
# scripts/run_daily_collect.py — cron이 호출
from src.services import seed_discovery, trend_refresh
if __name__ == "__main__":
    seed_discovery.run_all()        # 네이버 top 20 스냅샷
    trend_refresh.run_for_watched() # watch list 키워드 트렌드 갱신

# ui/pages/1_keyword_list.py — Streamlit
if st.button("YouTube 검증"):
    validate_keyword.run(selected_keyword)  # 수동 트리거
```

### Pattern 3: 텍스트 파일 시계열 — long-format per keyword + daily snapshot

**What:** 두 종류의 파일 레이아웃 혼합:
1. **Daily snapshot (소스가 list형):** `data/snapshots/naver/2026-05-10.csv` — 그날의 top 20 키워드 한 행씩. 날짜별 파일.
2. **Per-keyword long-format (소스가 시계열형):** `data/trends/keyword_slug.csv` — `date, value` 컬럼으로 append-only. 키워드별 파일.

**When to use:**
- snapshot: 한번에 list 전체를 가져와 누적할 때 (네이버 top 20 매일).
- per-keyword: 한 키워드당 긴 시계열을 자주 읽고/append할 때 (구글 트렌드 12주).

**Trade-offs:**
- Pro: 둘 다 텍스트 → diff·git·수동 수정 가능. 키워드별 분리는 scoring 시 한 키워드만 빠르게 로드. snapshot은 "그날 무엇이 떴는가" 감사가 쉬움.
- Con: 키워드 수 늘면 파일 폭증. 1인용·도메인 한정이라 수백 개 정도면 OK. 통합 분석 시 모든 파일 glob 필요.

**왜 "한 파일에 모든 키워드 통합 long-format"이 아닌가:** append 경합·파일 락 위험, 한 키워드만 보려 해도 전체 로드 필요, git diff 가독성 떨어짐. 수십 MB 넘으면 pandas read도 느려짐.

**왜 "키워드별 + 날짜별 양쪽으로 쪼개기"가 아닌가:** 같은 데이터 두 번 저장 = 동기화 버그. 한쪽이 source of truth.

### Pattern 4: 공통 데코레이터로 retry/cache/rate-limit 통합

**What:** 각 collector가 개별로 retry 로직을 갖지 말고 `collectors/_common.py`에 데코레이터 모아둠.

**When to use:** 외부 I/O 3개가 모두 비슷한 실패 패턴 (transient HTTP, rate limit, 차단). DRY + 정책 일원화.

```python
# collectors/_common.py
@retry(tries=3, backoff=2, exceptions=(HTTPError, TimeoutError))
@cache(ttl=timedelta(hours=24), key_fn=lambda kw: f"yt:{kw}")
def call(...): ...
```

**Trade-offs:**
- Pro: 정책 변경 한 곳. cache/retry 매트릭스 일관.
- Con: 데코레이터 순서 의존성 (cache가 retry보다 바깥 = 캐시 hit 시 retry 안 함, 일반적으로 원하는 동작).

**캐시 위치 결정:** Collector 레이어 (외부 호출 직전). Repository는 디스크 영구 저장, Cache는 호출 응답 일시 저장 — 역할 다름.

### Pattern 5: 단일 프로세스 vs 데몬+UI 분리 — 스크립트 + Streamlit 분리 (정답)

**Recommendation:** **분리한다.** 단, 같은 Python 프로젝트 내에서 진입점만 분리.

- **Streamlit 프로세스:** `streamlit run app.py` — 사용자가 열 때만 실행, 죽어도 데이터 수집 영향 없음.
- **수집 스크립트:** `python scripts/run_daily_collect.py` — `launchd`/`cron`이 매일 1회 호출, 작업 끝나면 프로세스 종료.

**왜 같은 프로세스에 묶지 않나:**
- Streamlit 안에서 background thread로 cron job 돌리면 UI 안 켰을 때 수집 안 됨.
- APScheduler를 Streamlit 안에 두면 사용자가 reload 시 중복 잡 발생.
- 별 프로세스로 분리하면 macOS `launchd`가 신뢰성 있게 관리 (sleep 후에도 catch-up 옵션 있음).

**왜 진짜 데몬은 안 만드나:** 1인용·하루 1회·수 분 작업 — 상시 띄울 이유 없음. `launchd` schedule이 데몬 역할 충분.

## Data Flow

### 자동 수집 흐름 (매일)

```
[launchd 06:00 KST]
       │
       ▼
[scripts/run_daily_collect.py]
       │
       ├──▶ services.seed_discovery.run_all()
       │       │
       │       ├──▶ NaverScraper.fetch_best_keywords(category, age)  [Collector]
       │       │       └─▶ Playwright + retry/rate_limit
       │       ├──▶ SnapshotRepo.save(date, keywords)                [Storage]
       │       └──▶ (옵션) NaverScraper.fetch_review_counts(top_products)
       │
       ├──▶ services.trend_refresh.run_for_watched()
       │       │
       │       ├──▶ TrendRepo.list_active_keywords()
       │       ├──▶ for kw: TrendsClient.fetch(kw, 12w)              [Collector + cache]
       │       └──▶ TrendRepo.append(kw, points)                     [Storage]
       │
       └──▶ services.scoring.run()
               │
               ├──▶ TrendRepo.load_all() + SnapshotRepo.load_recent()
               ├──▶ scoring.score_keyword(...) [pure]                [Domain]
               └──▶ ScoreRepo.save(date, scores)                     [Storage]
```

### 수동 검증 흐름 (사용자가 픽)

```
[사용자] ─▶ [Streamlit: 키워드 리스트] ─▶ "YouTube 검증" 클릭
                                               │
                                               ▼
                                  services.validate_keyword.run(kw)
                                               │
                                               ├──▶ YouTubeRepo.get_cached(kw, today)
                                               │       └─▶ hit이면 즉시 반환 (24h TTL)
                                               │
                                               ├──▶ miss: YouTubeClient.search(kw)   [Collector]
                                               │       └─▶ 상위 10 영상 + 채널 stats
                                               ├──▶ YouTubeRepo.save(kw, today, json)
                                               └──▶ return to UI ─▶ 차트·리스트 렌더
```

### 의존성 방향 (한 방향만, 절대 역행 금지)

```
ui  ──▶  services  ──▶  domain
                  ──▶  repositories  ──▶  (filesystem)
                  ──▶  collectors    ──▶  (external APIs)

scripts/  ──▶  services  (cron 진입점, UI를 우회)
```

- `domain/scoring.py`는 그 무엇도 import하지 않음 (numpy/pandas만).
- `repositories/`는 `domain/models`만 import.
- `collectors/`는 `domain/models`만 import.
- `services/`는 위 셋 전부 import 가능.
- `ui/`, `scripts/`만 `services/` import.

## 빌드 순서 함의 (의존성 기반)

**Phase 순서는 의존성 그래프를 따른다.** 위→아래로 빌드:

1. **기반: 도메인 모델 + 1차 Repository (텍스트 파일 I/O)**
   - `domain/models.py` (Keyword, Snapshot, TrendPoint dataclass)
   - `repositories/snapshot_repo.py`, `trend_repo.py`
   - 단위 테스트 가능 — 외부 I/O 없음.
   - **이게 먼저인 이유:** 모든 collector·service가 이걸 통해 데이터 전달.

2. **Collector 1개 (가장 위험한 것 = 네이버 스크래퍼) 단독**
   - `collectors/naver_scraper.py` — Playwright 셋업, 셀렉터 검증.
   - 별도 phase로 분리 권장 — risk 최고, 셀렉터 깨질 시 fallback 정책 필요.
   - End-to-end로 `naver → snapshot_repo`까지만 동작하게.

3. **Scoring (pure domain) — 데이터 누적 안 기다려도 됨**
   - `domain/scoring.py` — 합성 데이터로 단위 테스트.
   - 시즌성 보정은 작년 데이터 부재로 phase 1에선 미분만, 시즌성은 v2 플래그로.

4. **나머지 Collector들 + 캐싱 인프라**
   - `_common.py` (retry/cache/rate_limit)
   - `trends_client.py`, `youtube_client.py`
   - YouTube는 quota 위험 → 캐시 먼저 검증 후 활성.

5. **Service 오케스트레이션**
   - `seed_discovery`, `trend_refresh`, `validate_keyword`
   - Collector + Repo + Scoring 묶음. 이 시점에 자동 수집 cron 가능.

6. **Scheduler 통합**
   - `launchd` plist 또는 APScheduler 스크립트. 매일 자동 실행 검증.

7. **UI (Streamlit)**
   - 마지막. 데이터 + 점수가 이미 누적된 상태에서 시각화에 집중.
   - **UI를 먼저 만들지 않는 이유:** mock 데이터로 만들면 진짜 데이터 들어왔을 때 형태 안 맞아 재작업.

8. **리포트 (선택)**
   - 주간 푸시 — UI/데이터 모두 안정된 후.

**병렬 가능 구간:**
- Phase 3(scoring)은 Phase 2(naver scraper) 진행 중에 합성 데이터로 병렬 가능.
- Phase 4 collector들은 Phase 5 service 골격과 동시 진행 가능.

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1인용, watch list ≤ 50 키워드 | 현재 구조 그대로 충분 — 텍스트 파일 + Streamlit |
| 200+ 키워드, 1년 누적 | TrendRepo를 Parquet로 교체 (read 속도). Repo 인터페이스 덕에 도메인 영향 없음 |
| 다중 사용자 (out of scope, but) | Streamlit → FastAPI + DB(Postgres) 마이그레이션. Service 레이어가 그대로 재사용 가능 |

### Scaling Priorities

1. **첫 병목: 네이버 스크래퍼 차단** — 셀렉터 변경 감지 + 마지막 성공 fallback. 아키텍처 문제 아님, 운영 문제.
2. **두 번째: TrendRepo CSV 로드 시간** — 키워드 100+ × 12주 = 미미하지만 1년+ 누적 시 Parquet 고려.
3. **세 번째: YouTube API 쿼터** — 캐시 TTL 길게 + 사용자가 인식하게 UI에 "캐시 24h" 표시.

## Anti-Patterns

### Anti-Pattern 1: Streamlit 안에 schedule/background loop 박기

**What people do:** `app.py` 안에서 `threading` 또는 `APScheduler`로 매일 수집 잡 돌림.
**Why it's wrong:** UI 안 켰을 때 수집 안 됨. 사용자가 페이지 reload하면 잡 중복 등록. Streamlit rerun 모델과 상극.
**Do this instead:** 수집은 `scripts/run_daily_collect.py` + `launchd`. UI는 결과만 읽기.

### Anti-Pattern 2: Collector가 직접 파일에 쓰기

**What people do:** `naver_scraper.py`에서 `df.to_csv("data/...")` 직접 호출.
**Why it's wrong:** 파일 경로·포맷 규칙이 collector마다 흩어짐. 포맷 바꾸려면 collector 모두 수정.
**Do this instead:** Collector는 in-memory 객체만 반환. 파일 I/O는 Repository에서.

### Anti-Pattern 3: Scoring 함수 안에서 파일 읽기

**What people do:** `score_keyword(keyword_name)` 안에서 `pd.read_csv(...)`.
**Why it's wrong:** 단위 테스트 불가. 스코어링 로직 변경마다 파일 셋업 필요. 시즌성 보정처럼 다른 데이터 결합 시 의존성 폭발.
**Do this instead:** `score_keyword(trend_df, last_year_df)` — DataFrame을 인자로 받는 pure 함수. 호출자(service)가 로딩 책임.

### Anti-Pattern 4: 모든 데이터를 한 거대 CSV에

**What people do:** `data/all.csv`에 keyword/date/value/source 등 모두 long-format으로.
**Why it's wrong:** append 경합, 한 키워드 보려 해도 전체 로드, git diff 폭발, 한 행 깨지면 전체 위험.
**Do this instead:** snapshot은 날짜별, 시계열은 키워드별. 위 Pattern 3.

### Anti-Pattern 5: 자동 트리거에 YouTube API 묶기

**What people do:** "기왕 매일 도는 김에 watch list 키워드도 YouTube로 자동 검증."
**Why it's wrong:** 10k/day quota를 watch list 30개 × 검색+영상 detail = 수천 유닛 빠르게 소진. 진짜 픽 시 호출 못 함.
**Do this instead:** YouTube는 무조건 사용자 수동 트리거 + 24h 캐시. `services.validate_keyword`에서만 호출.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| 네이버플러스 스토어 | Playwright headless, 명시적 wait, User-Agent 회전 | 동적 페이지, 셀렉터 변경 감지 알림 필수, 마지막 성공 fallback |
| Google Trends | pytrends 라이브러리 (비공식) | 요청 간격 ≥ 1s, 차단 시 exponential backoff, 24h 캐시 |
| YouTube Data API v3 | google-api-python-client + API key | 쿼터 10k/day, search.list = 100 units, 캐시 24h, 수동 트리거 only |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| ui ↔ services | 직접 함수 호출 | Streamlit이 service 함수를 sync 호출. async 불필요 (단일 사용자). |
| scripts ↔ services | 직접 함수 호출 | cron 진입점이 같은 service 모듈 import. |
| services ↔ collectors | 직접 함수 호출 | Service가 collector를 직접 호출. 큐 불필요. |
| services ↔ repositories | 직접 함수 호출 | 동기 파일 I/O. SQLite 도입 시에도 인터페이스 유지. |
| scheduler ↔ scripts | OS 레벨 (launchd plist / cron line) | 프로세스 격리. 실패 로그는 stdout → 파일 redirect. |

## Sources

- Layered architecture / Repository pattern: 표준 Python 데이터 파이프라인 패턴 (Cosmic Python, "Architecture Patterns with Python", Percival & Gregory) — HIGH 신뢰
- Streamlit과 백그라운드 작업: Streamlit 공식 docs ("Streamlit is not designed for background tasks") — 별도 프로세스 권장 — HIGH
- launchd vs cron on macOS: Apple Developer docs — HIGH
- pytrends 비공식 API 차단 패턴: 커뮤니티 이슈 트래커 — MEDIUM
- YouTube Data API quota costs: Google 공식 quota 문서 (search.list = 100, videos.list = 1) — HIGH

---
*Architecture research for: 로컬 1인용 키워드 헌터 도구*
*Researched: 2026-05-10*
