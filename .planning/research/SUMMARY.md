# Project Research Summary

**Project:** YouTube 구매전환 키워드 헌터
**Domain:** 한국어 웹 스크래핑 + 트렌드 분석 + YouTube API 검증 (1인 로컬 데이터 파이프라인 + Streamlit 대시보드)
**Researched:** 2026-05-10
**Confidence:** MEDIUM-HIGH

## Executive Summary

50대 건강기능식품 도메인 1인용 로컬 키워드 발굴 도구. 기성 도구(VidIQ, 블랙키위, Glimpse)와 달리 **네이버플러스 스토어 베스트셀러를 시드로 쓰고**, 영상 수를 양의 신호로 해석하며, 리뷰수 증가율로 인위 트래픽을 라벨링한다. 표준 빌드 방식은 **Layered + Repository** 아키텍처(collectors → repositories → domain → services → ui)이며, Playwright + pytrends-modern + google-api-python-client + Streamlit + APScheduler/launchd 조합이 무료 의존성 제약 안에서 가장 검증된 스택이다.

스코어링은 4주 1차/2차 미분 기반이지만 표본이 작아 사전 스무딩과 절대값 게이트가 필수. 시즌성 보정은 작년 데이터 부재로 첫 12개월 OFF. 핵심 리스크 4종: (1) 네이버 SPA 셀렉터 silent failure, (2) YouTube 일일 10K 쿼터 폭발, (3) pytrends 정규화값을 절대량으로 오해, (4) "어뷰징 자동 판별"의 false negative. 모두 phase 1~3에서 status 컬럼·쿼터 카운터·앵커 정규화·라벨링(필터링 X) 패턴으로 선제 대응.

빌드 순서: **저장 스키마 → 가장 위험한 collector(네이버) 단독 → pure scoring → 나머지 collector + 캐싱 → service 오케스트레이션 → scheduler → UI 마지막**. UI를 먼저 만들면 mock 형태가 어긋나 재작업. Over-engineering 회피가 명시 제약, MVP까지 SQLite도 금지.

## Key Findings

### Recommended Stack

Python 3.12 + Streamlit + Playwright + google-api-python-client + pytrends-modern. uv 패키지 매니저, CSV 메인 저장소, diskcache는 휘발성 캐시.

- **Python 3.12** — 라이브러리 호환성 안정 (3.13 GIL-free 미성숙)
- **Playwright 1.59** — SPA 스크래핑, snxbest 강한 안티봇 미확인
- **google-api-python-client 2.150+** — YouTube Data API v3 공식
- **pytrends-modern 0.2.5** — 원조 pytrends는 2025-04 archive
- **Streamlit 1.50 + Plotly 5.24** — 1인 로컬 + 한글 폰트
- **APScheduler 3.11 + launchd hybrid** — 자동 수집
- **pandas 2.2 / pydantic 2 / tenacity 9 / diskcache 5.6**
- **uv + ruff + pytest**

### Expected Features

**Must have (table stakes):**
- 키워드 리스트 뷰 (정렬·필터)
- 12주 시계열 차트
- 유튜브 상위 영상 리스트
- 데이터 갱신 시각·실패 알림
- CSV 내보내기

**Should have (차별점):**
- 네이버플러스 스토어 베스트 시드 자동 발굴
- 4주 상승률 + 가속도 스코어링
- 영상 수 = 양의 가중 (도메인 역발상)
- 리뷰수 증가율 라벨 (필터 X)
- 베스트 페이지 직링
- 수동 트리거 검증 흐름
- 로컬 파일 시계열 누적

**Defer (v2+):**
- LLM 콘텐츠 앵글/제목, 댓글 분석
- 시즌성 자동 활성화 (1년 후)
- 주간 이메일 리포트 (v1.x)
- 카테고리 확장

### Architecture Approach

**Layered + Repository 4계층** — collectors → repositories → domain (pure) → services → ui/scripts. UI(Streamlit)와 cron(scripts/) 진입점 분리, service 모듈 공유.

**Major components:**
1. **Collectors** — naver_scraper(Playwright), trends_client(pytrends-modern), youtube_client(Data API). `_common.py` retry/cache/rate_limit
2. **Repositories** — snapshot_repo, trend_repo, youtube_repo, score_repo
3. **Domain (pure)** — scoring.py, models.py — 단위 테스트 100% 가능
4. **Services** — seed_discovery, trend_refresh, validate_keyword
5. **UI** — Streamlit pages
6. **Scheduler** — launchd plist + APScheduler hybrid

데이터 레이아웃: `data/snapshots/naver/YYYY-MM-DD.csv` + `data/trends/<keyword>.csv` (long-format).

### Critical Pitfalls

1. **네이버 셀렉터 silent failure** — status=success/partial/failed + 카나리 키워드 + raw HTML 덤프
2. **YouTube 쿼터 폭발** — `QUOTA_COST` 상수, 누적 카운터, 8K hard stop, search→videos.list batch, 24h 캐시
3. **pytrends 정규화값 오해** — 동일 payload 5개 한도, 앵커 키워드 재정규화, 평균 < 30 노이즈 분류
4. **가속도 노이즈** — 7일 이동평균, 절대값 게이트, 첫 8주 2차 미분 비활성화
5. **어뷰징 false negative** — 자동 필터 금지, 라벨링만
6. **Over-engineering** — MVP까지 SQLite/SQLAlchemy/FastAPI 금지, `wc -l *.py` < 1500
7. **한글 키워드 분산** — `unicodedata.normalize("NFC")` + canonical key + 동의어 사전

## Implications for Roadmap

### Phase 1: 스캐폴딩 + 저장 스키마 + Repository
**Rationale:** 모든 데이터가 Repository를 통해 흐름. status 컬럼을 처음부터 안 박으면 무결성 회복 비용 HIGH.
**Delivers:** uv 초기화, dataclass 모델, 3-state status 스키마, .env/.gitignore, README "개인 사용 한정"

### Phase 2: 네이버 베스트 스크래퍼 (가장 위험한 collector 단독)
**Rationale:** 셀렉터 깨짐이 single point of failure. 다른 phase 전 패턴 검증 필요.
**Delivers:** Playwright + selectors.yaml, 카나리 검증, NFC 정규화, 일일 top 20 + 리뷰수, end-to-end naver→snapshot_repo
**Uses:** Playwright 1.59, BeautifulSoup, tenacity

### Phase 3: Pure Scoring (Phase 2와 병렬 가능)
**Rationale:** I/O 없는 pure function — 합성 데이터로 단위 테스트.
**Delivers:** scoring.py (4주 + 7일 스무딩 + 가속도 + 게이트), `ENABLE_SEASONALITY=False`, pytest 회귀

### Phase 4: 트렌드 + YouTube Collector + 캐싱 인프라
**Rationale:** 두 collector 모두 쿼터/차단 위험. 캐시·카운터 함께 도입.
**Delivers:** trends_client(앵커, geo=KR, 5초 간격), youtube_client(search→videos batch, fields, ETag), diskcache 24h, QUOTA_COST + 8K hard stop

### Phase 5: Service 오케스트레이션
**Rationale:** Collector + Repo + Scoring 합성. 자동/수동 트리거가 같은 함수 공유.
**Delivers:** seed_discovery, trend_refresh, validate_keyword (수동 only — 자동에 YouTube 절대 묶지 않음)

### Phase 6: Scheduler 통합
**Delivers:** scripts/run_daily_collect.py, launchd plist, 로그 redirect

### Phase 7: Streamlit UI
**Rationale:** 진짜 데이터 누적 후 시각화 형태 안정.
**Delivers:** pages, 점수 분해, 12주 차트, 영상 리스트(업로드 ≤ 90일), 베스트 직링, 어뷰징 라벨, 127.0.0.1 바인드

### Phase 8 (선택, v1.x): 리뷰수 라벨 + 주간 리포트
**Rationale:** 핵심 차별점이지만 상품 단위 모델 추가. v1 검증 후.

### Phase Ordering Rationale
- 위험 우선: 네이버(Phase 2)가 SPOF
- Pure → I/O 병렬: Phase 3은 Phase 2와 병렬 가능
- Collector 묶음: trends + youtube가 캐시 인프라 공유
- UI 마지막: mock 재작업 회피
- 자동화는 service 검증 후

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM-HIGH | 공식 문서 + 다중 소스, pytrends-modern 커뮤니티 작아 plan B 필요 |
| Features | MEDIUM-HIGH | 기성 도구 비교 검증, 구매전환 신호는 도메인 가설 |
| Architecture | HIGH | 표준 Layered + Repository, Streamlit/launchd 분리 공식 권고 |
| Pitfalls | MEDIUM-HIGH | 일반론 HIGH, 네이버 특정 패턴 MEDIUM |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address
- snxbest 실제 셀렉터·차단 강도 (Phase 2 1일 실측)
- 시즌성 보정 활성화 방법 (pytrends 5년 윈도우 활용 가능?)
- 리뷰수 어뷰징 임계값 (운영 1~2개월 후 튜닝)
- scoring 절대값 게이트 임계값 (실측 후 조정)
- launchd vs APScheduler hybrid 운영 부담 (1주 후 단일화 검토)
