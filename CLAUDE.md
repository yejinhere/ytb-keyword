<!-- GSD:project-start source:PROJECT.md -->
## Project

**YouTube 구매전환 키워드 헌터**

중년 대상 건강기능식품·영양제 유튜브 채널을 위한 키워드 발굴·검증 도구. 단순 트래픽이 아니라 시청자가 실제로 **물건을 사는** 콘텐츠를 만들 수 있도록, 아직 완전히 대중화되진 않았지만 검색·구매가 함께 상승하는 신흥 트렌드 키워드를 잡아낸다. 본인이 로컬 맥북에서 직접 돌리는 1인용 도구.

**Core Value:** **구매 전환이 따라오는 신흥 트렌드 키워드를, 콘텐츠를 만들기 전에 미리 검증할 수 있어야 한다.**

검색량이 많아도 구매로 이어지지 않는 키워드, 또는 이미 포화된 키워드는 의미가 없다. "구매가 같이 따라오는, 지금 막 떠오르는 키워드"를 잡는 것이 이 도구의 존재 이유다.

### Constraints

- **Tech stack**: Python + Streamlit(또는 FastAPI+간단 HTML) — 스크래핑·시계열 데이터 처리가 압도적 비중, 본인이 익숙한 환경
- **Storage**: 로컬 텍스트 파일(CSV/JSON) — 매일 top 20 스냅샷 누적, 클라우드 비용 0원, DB 셋업 부담 없음
- **Deployment**: 로컬 맥북/PC만, 클라우드 배포 없음
- **API 의존성**: 네이버 공식 검색 API 키 사용 안 함 — 스크래핑(Playwright)으로 우회
- **유료 의존성 금지**: Sezzle·Bluekai 등 유료 트렌드 도구 사용 안 함, 모두 무료 수단으로 해결
- **유튜브 API 쿼터**: YouTube Data API v3 일일 10,000 유닛 제한 — 사용자가 픽한 키워드만 수동으로 호출하므로 일상 부하는 낮음, 그래도 캐싱은 기본으로
- **개인 사용**: 1인용, 다중 사용자·인증·결제 등 SaaS 기능 불필요
<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->
## Technology Stack

## Recommended Stack
### Core Technologies
| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.12.x (LTS급) | 런타임 | 3.13은 GIL-free 실험 단계, 3.12가 라이브러리 호환성 가장 안정. asyncio·typing 성숙 |
| Playwright (Python) | 1.59.x | snxbest.naver.com 동적 렌더링 스크래핑 | 네이버는 Cloudflare 같은 강한 안티봇이 아니므로 stealth 불필요. Playwright 공식 지원·셀렉터 신뢰성·async 우수. MIT 라이선스, 무료 |
| google-api-python-client | 2.150+ | YouTube Data API v3 호출 | 구글 공식 클라이언트. ETag/캐싱·fields 파라미터 등 쿼터 절감 기능 풀 지원. Apache 2.0, 무료 |
| pytrends-modern | 0.2.5 (2026-03-05 업데이트) | Google Trends 추세 수집 | 원조 pytrends는 **2025-04-17 archive됨 (사용 금지)**. pytrends-modern은 retry·async·rate-limit 패치 포함된 활성 fork. 무료 |
| Streamlit | 1.50+ (2026 라인) | 가벼운 웹 UI + 대시보드 | 1인 로컬용 끝판왕. Plotly 네이티브 통합, externally hosted font(Noto Sans KR) 지원, Python 스크립트 = 앱. Apache 2.0 |
| Plotly (Python) | 5.24+ | 12주 추세 그래프, 인터랙티브 차트 | Streamlit `st.plotly_chart`와 1급 통합. matplotlib 대비 한글 폰트·인터랙션 우수. MIT |
| pandas | 2.2+ | 시계열 처리, CSV/Parquet I/O | 표준. 시계열 인덱싱·rolling·diff(가속도 계산)에 필수 |
| APScheduler | 3.11.x | 일일 자동 시드 발굴 + 트렌드 수집 | 순수 Python·크로스플랫폼·cron-style 트리거. 앱 내부에서 돌리면 launchd plist 관리 불필요 |
### Supporting Libraries
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | 0.27+ | 가벼운 HTTP 호출 (네이버 정적 fragment, RSS 등) | Playwright 안 써도 되는 단순 GET일 때. requests보다 async·HTTP/2 지원 |
| beautifulsoup4 + lxml | 4.12 / 5.x | Playwright가 렌더한 HTML 파싱 | DOM 추출은 BS4가 더 짧고 안전 |
| tenacity | 9.x | 재시도 로직 (pytrends·YouTube API rate limit) | 모든 외부 API 호출 래핑. 지수 백오프 표준 |
| python-dotenv | 1.x | YouTube API 키 등 시크릿 관리 | `.env` 파일에 키 저장, git ignore |
| diskcache | 5.6+ | YouTube API 응답 24h 캐싱 | SQLite 기반 영속 캐시. 쿼터 절약의 핵심. 키별 TTL 지원 |
| pydantic | 2.x | 키워드/스코어 데이터 모델 | 타입 안전성. Streamlit 상태 관리와 잘 맞음 |
### Development Tools
| Tool | Purpose | Notes |
|------|---------|-------|
| uv | 패키지·가상환경 관리 | 2026 시점 Python 패키징 사실상 표준. pip+venv보다 10~100배 빠름. `uv sync` 한 줄로 환경 재현 |
| ruff | 린트 + 포맷 | black+flake8+isort 통합 대체. 단일 도구 |
| pytest | 단위 테스트 | 스코어링 함수 (4주 상승률·가속도) 회귀 방지 |
## Installation
# uv 기반 (권장)
# Core
# Supporting
# Dev
# Playwright 브라우저 바이너리 (Chromium만으로 충분)
## Storage Decision (텍스트 우선 제약)
| 형식 | append 비용 | 시계열 쿼리 | 텍스트 여부 | 추천 용도 |
|------|------------|-------------|-------------|-----------|
| **CSV** | O(1) (line append) | 느림 (full scan) | 텍스트 ✓ | **일일 top20 스냅샷 누적 (메인 저장)** |
| JSON Lines (`.jsonl`) | O(1) | 느림 | 텍스트 ✓ | 중첩 구조(상위 영상 리스트 등) 스냅샷 |
| Parquet | append 어려움 (재기록) | 매우 빠름 | 바이너리 ✗ | 사용자 제약상 제외 |
| SQLite | O(log n) | 빠름 | 바이너리(.db) ✗ | diskcache 내부 사용에만 한정 |
- CSV는 손으로 열어볼 수 있고 git diff 가능 → 1인 로컬 도구 디버깅에 유리
- 누적 시계열은 단일 long-format CSV에 일자별 append, pandas로 읽어 pivot
- 12주(=84일) × 키워드 100개 수준은 CSV로 전혀 문제 없음 (수십만 행까지)
- Parquet은 사용자 제약(텍스트 선호)으로 제외 — 데이터 1GB 넘어가면 그때 재고
## Scheduler Decision
| 옵션 | 장점 | 단점 | 평가 |
|------|------|------|------|
| **APScheduler (앱 내부)** | Streamlit 앱과 동일 프로세스에서 cron 표현식 사용. 코드만 보면 됨 | 앱이 떠 있을 때만 동작 | **권장** — 1인용은 앱 켜진 동안 발굴 충분 |
| launchd (`.plist`) | macOS 네이티브, 앱 꺼져있어도 실행 | plist XML 작성·디버깅 번거로움. 로그가 분리됨 | 매일 백그라운드 자동 발굴 절대 필요할 때만 |
| cron | 친숙 | macOS 14+ Full Disk Access 권한 이슈 빈발. launchd가 공식 권장 | 비추 |
| 단순 `while True + sleep` | 가장 단순 | 시각 기반 트리거 직접 구현 부담 | 비추 |
## Alternatives Considered
| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Playwright | nodriver (구 undetected-chromedriver 후계자, 2025-11 release) | 네이버가 향후 Cloudflare/DataDome 같은 강한 안티봇 도입 시. 현 시점 snxbest는 평범한 SPA여서 Playwright 충분 |
| Playwright | Selenium | 비추. 안티봇 회피·async·DX 모두 Playwright가 우위 |
| Playwright | playwright-stealth | 차단 빈발 시 1차 시도. 단 효과는 nodriver/Patchright보다 약함 |
| pytrends-modern | trendspyg (flack0x/flack0x) | pytrends-modern이 막힐 경우 plan B. 188K config 옵션 광고 → 오버엔지니어링 느낌, fork 커뮤니티 작음 |
| pytrends-modern | SerpApi Google Trends | **유료 — 사용자 제약 위반, 사용 금지** |
| google-api-python-client | youtube-search-python (비공식) | 비추. 비공식·유튜브 HTML 파싱 의존 → 차단 위험. 공식 API 10K 쿼터로 충분 |
| Streamlit | Gradio | 비추. ML 데모 특화, 일반 대시보드는 Streamlit이 컴포넌트·사이드바·캐시 압도 |
| Streamlit | Dash | 더 강력하지만 학습 곡선·코드 양 증가. 1인용 MVP 오버킬 |
| Streamlit | FastAPI + HTMX | 풀 컨트롤 필요할 때. 단 차트/UI 컴포넌트 직접 구현 부담 |
| APScheduler | launchd | 백그라운드 자동 실행 필수일 때 (위 hybrid 권장 참고) |
| CSV | DuckDB on Parquet | 데이터 수십 GB 가면 그때. 현재는 텍스트 제약 + 규모상 과함 |
## What NOT to Use
| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **pytrends (원조, GeneralMills)** | 2025-04-17 archive. Google Trends 내부 API 변경 시 패치 안 됨 | pytrends-modern |
| **undetected-chromedriver** | 2025-02 deprecated. Cloudflare 탐지됨 | Playwright (현 도메인) / nodriver (필요 시) |
| **youtube-search-python 비공식 wrapper** | YouTube HTML 파싱 의존 → ToS 위험 + 빈번한 깨짐 | google-api-python-client (공식, 무료 10K/day) |
| **SerpApi, Bright Data, ScrapingBee, Glimpse API** | 모두 유료. 사용자 제약 위반 | pytrends-modern + Playwright 직접 |
| **requests (동기) for scraping** | snxbest는 JS 렌더링 필요 → HTML 비어있음 | Playwright |
| **MongoDB, Postgres, Redis** | 1인 로컬 + 텍스트 우선 제약 위반. 운영 부담 | CSV + diskcache(SQLite 내부) |
| **Selenium** | DX, 안티봇, async 모두 Playwright에 밀림. 새로 시작할 이유 없음 | Playwright |
| **conda/Anaconda** | 무겁고 느림 | uv + venv |
| **cron** on macOS 14+ | Full Disk Access 권한 이슈, launchd가 공식 | launchd 또는 APScheduler |
## Stack Patterns by Variant
- Playwright → **nodriver**로 교체 (CDP 직통, 자동화 시그니처 없음)
- 또는 Playwright + `playwright-stealth` 플러그인 추가
- 요청 간격 jitter 추가, User-Agent rotation
- Confidence: MEDIUM — 현 시점 snxbest 차단 강도 미확인
- 요청 간격 30~60s로 증가 + tenacity 백오프
- 그래도 막히면 → 한국 지역 IP를 쓰는 무료 VPN 단발성, 또는 12주치 한 번에 받고 캐싱
- 최후: Google Trends UI에서 CSV 수동 다운로드 → 폴더 drop-in 폴백
- `fields=items(id,snippet/title,statistics/viewCount,statistics/subscriberCount)` 명시 — 응답 사이즈 절감
- ETag + diskcache 24h TTL — 동일 키워드 재호출 0 unit
- search.list (100 unit) → videos.list (1 unit) 분리: 캐시된 video ID는 stats만 갱신
- Reddit/공식 가이드: 50~80% 쿼터 절감 가능
## Version Compatibility
| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Python 3.12 | Playwright 1.59, Streamlit 1.50+, pandas 2.2+ | 모두 3.12 1급 지원 |
| Streamlit 1.50+ | Plotly 5.24+ | `st.plotly_chart` API. 2026 릴리스에서 `**kwargs` deprecated → `config=` 사용 |
| Playwright 1.59 | Chromium 자동 번들링 | `playwright install chromium`만 실행 |
| google-api-python-client 2.x | Python 3.7+ | 매우 안정. discovery doc 자동 갱신 |
| pytrends-modern 0.2.5 | Python 3.9+ | async API 사용 시 httpx 의존 |
| APScheduler 3.11 | 모든 OS | 4.x는 큰 폭 API 변경, 3.11 LTS급 추천 |
## License Audit (사용자 "유료 의존성 금지" 제약 충족 확인)
| Package | License | 무료 여부 |
|---------|---------|----------|
| Python | PSF | ✅ |
| Playwright | Apache 2.0 | ✅ |
| google-api-python-client | Apache 2.0 | ✅ (YouTube API 자체도 일일 10K unit 무료) |
| pytrends-modern | MIT/Apache (fork 라이선스 GeneralMills 원본 따름) | ✅ |
| Streamlit | Apache 2.0 | ✅ |
| Plotly | MIT | ✅ |
| pandas | BSD-3 | ✅ |
| APScheduler | MIT | ✅ |
| nodriver (옵션) | (확인 필요, GitHub 공개 OSS) | ✅ 무료 |
| diskcache | Apache 2.0 | ✅ |
| uv | MIT/Apache 2.0 (Astral) | ✅ |
## Sources
- [nodriver PyPI / GitHub (ultrafunkamsterdam)](https://github.com/ultrafunkamsterdam/nodriver) — 2025-11 successor of undetected-chromedriver, MEDIUM confidence
- [Browsers benchmark (techinz)](https://github.com/techinz/browsers-benchmark) — Nodriver vs Playwright vs Selenium 안티봇 통과율, MEDIUM
- [Castle.io: From Puppeteer stealth to Nodriver](https://blog.castle.io/from-puppeteer-stealth-to-nodriver-how-anti-detect-frameworks-evolved-to-evade-bot-detection/) — 안티디텍트 진화, MEDIUM
- [Scrapfly: Bypass Cloudflare 2026](https://scrapfly.io/blog/posts/how-to-bypass-cloudflare-anti-scraping/) — 현 시점 차단 회피 권장, MEDIUM
- [Glimpse: PyTrends archived 2025-04-17](https://meetglimpse.com/software-guides/pytrends-alternatives/) — pytrends archive 사실 확인, HIGH
- [pytrends-modern PyPI](https://pypi.org/project/pytrends-modern/0.2.4/) — 활성 fork, 2026-03 업데이트, HIGH
- [trendspyg GitHub (flack0x)](https://github.com/flack0x/trendspyg) — 대안 평가, MEDIUM
- [YouTube Data API quota 공식 문서](https://developers.google.com/youtube/v3/getting-started) — 10K unit/day, search 100 unit, HIGH
- [Phyllo: YouTube API 2026 quota 가이드](https://www.getphyllo.com/post/youtube-api-limits-how-to-calculate-api-usage-cost-and-fix-exceeded-api-quota) — 캐싱·fields 절감, MEDIUM
- [APSoft: YouTube API quota 절감 (50-80%)](https://apsoft.com/archives/reducing-the-impact-of-youtubes-api-quota/) — 최적화 수치, MEDIUM
- [Streamlit 2026 release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) — 외부 폰트(Noto Sans KR) 지원, plotly_chart kwargs deprecated, HIGH
- [Playwright Python PyPI](https://pypi.org/project/playwright/) — 1.59 최신, Apache 2.0, HIGH
- [APScheduler 공식](https://apscheduler.com/) — 3.11.2 안정, 크로스플랫폼, HIGH
## Confidence Summary
| Decision | Confidence | Reason |
|----------|-----------|--------|
| Playwright over nodriver (현 시점) | HIGH | snxbest는 Cloudflare 등 강한 안티봇 미확인. Playwright가 DX·문서 우위 |
| pytrends-modern over pytrends | HIGH | 원조 archive 확인됨 |
| google-api-python-client | HIGH | 공식, 대안(비공식)은 위험 |
| Streamlit over Gradio/Dash/HTMX | HIGH | 1인 로컬 + Plotly + 한글 폰트 모두 충족 |
| CSV over Parquet/SQLite | HIGH | 사용자 제약 명시 + 규모 적합 |
| APScheduler + launchd hybrid | MEDIUM | 두 가지 다 운영 부담 약간. 단순 launchd 단독도 정당화 가능 |
| Python 3.12 over 3.13 | MEDIUM | 3.13 GIL-free는 라이브러리 호환성 아직 불완전 |
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
