# Pitfalls Research

**Domain:** 중년(50대+) 건강기능식품 키워드 헌터 (Python 1인 로컬 도구, 비공식 스크래핑+무료 API)
**Researched:** 2026-05-10
**Confidence:** MEDIUM-HIGH (도메인 일반론은 HIGH, 네이버플러스 스토어 특정 셀렉터/차단 패턴은 MEDIUM — 실측 필요)

---

## Critical Pitfalls

### Pitfall 1: 네이버 동적 페이지 셀렉터 변경을 "조용한 실패"로 흘려보내기

**What goes wrong:**
`snxbest.naver.com/keyword/best`는 React/Next 기반 SPA로 추정. 클래스명이 해시(`_2Kj3a` 같은 빌드 산출물)인 경우가 많아 배포 한 번이면 셀렉터가 통째로 깨진다. 스크래퍼가 빈 리스트를 반환해도 예외는 안 나기 때문에, 매일 "오늘 top 20: []"이 누적되며 시즌성 보정용 작년 데이터가 영원히 비어버린다.

**Why it happens:**
- `page.query_selector_all()`이 빈 리스트를 정상 반환값으로 취급
- "성공/실패"만 로깅하고 "결과 개수가 평소와 다른지"는 로깅 안 함
- 매일 자동 실행 → 사람이 며칠간 안 봄

**How to avoid:**
- **invariant 체크**: top 20 페이지에서 결과 < 10개면 무조건 alert + 스냅샷 저장 안 함 (null로 기록, 0이나 빈 배열 금지)
- **셀렉터 다중화**: 텍스트 기반 fallback (`text="베스트 키워드"` 근처 li) + 클래스 기반 둘 다 시도
- **HTML 원본 보존**: 스냅샷 실패/이상 시 그날 raw HTML을 `debug/YYYY-MM-DD.html`로 덤프 → 셀렉터 수리 시 사후 분석 가능
- **카나리 키워드**: 평소에 늘 등장하는 일반 키워드(예: "오메가3", "루테인")가 결과에 없으면 셀렉터 의심

**Warning signs:**
- 일일 top 20 길이가 며칠 연속 같은 비정상 숫자(0, 1, 3 등)
- 동일 키워드만 반복 등장 (캐시·정적 fallback 의심)
- 페이지 로드 시간이 평소 대비 2배 이상 (CAPTCHA 페이지 가능성)

**Phase to address:** Phase 2 (네이버 스크래퍼) — 셀렉터 invariant + HTML 덤프는 첫 구현부터 포함

---

### Pitfall 2: pytrends "0-100"을 절대 검색량으로 오해

**What goes wrong:**
pytrends가 돌려주는 점수는 **요청한 키워드 그룹 + 기간 + 지역 윈도우 내 상대 정규화값**이다. 100은 "그 윈도우에서 가장 많이 검색된 시점"을 의미할 뿐, 다른 키워드와 그대로 비교하면 안 된다. 그런데 "오메가3=80, 루테인=100" 같은 출력을 보고 "루테인이 더 인기"라고 결론내기 쉽다 — 두 키워드를 따로 호출하면 둘 다 100이 찍힌다.

**Why it happens:**
- 대시보드 UX가 숫자를 같은 컬럼에 보여주면 비교 가능해 보임
- pytrends 문서가 정규화 공식을 명확히 설명하지 않음 (Google이 비공개)
- 가속도(2차 미분) 계산 시 정규화의 비선형성이 도함수에 노이즈로 들어감

**How to avoid:**
- **항상 같은 payload에서 비교**: 비교하려는 키워드 N개를 한 번의 `build_payload()`에 같이 넣기 (Google Trends 한도: 5개/호출)
- **5개 초과 시 앵커 키워드 사용**: 모든 배치에 공통 앵커("비타민" 같은 안정 키워드) 넣고 앵커 기준 재정규화
- **절대량이 필요하면 쓰지 말기**: 트렌드는 "추세 방향"용으로만, 절대 검색량은 네이버 데이터랩 또는 YouTube 검색결과 수로 대체
- **변동성 가드**: 12주 평균이 30 미만인 키워드는 "검색량 자체가 너무 작아 노이즈"로 분류

**Warning signs:**
- 동일 키워드인데 호출마다 점수가 다름 (당연한 일인데 버그로 오해)
- 키워드 추가/제거 시 다른 키워드 점수가 출렁임 (정규화 재실행)
- "급상승률 +200%"인데 절대값은 5→15 (작은 수의 큰 비율 = 노이즈)

**Phase to address:** Phase 3 (트렌드 검증) — 스코어링 함수 작성 전 정규화 의미를 코드 주석/문서로 명시

---

### Pitfall 3: YouTube `search.list` 쿼터 폭발 (100 units/call)

**What goes wrong:**
일일 한도 10,000 units. `search.list` 한 번 호출 = 100 units → 하루 100번이면 끝. 픽한 키워드 10개를 페이지네이션 5장씩 돌리면 50번 = 5,000 units. 거기에 채널 구독자수 보강을 위해 `channels.list`까지 (1 unit) 부르면 한 세션이 끝나도 한도 절반. 다음날 픽이 추가되면 즉시 ResourceExhausted.

**Why it happens:**
- 개발 중 반복 테스트에서 캐싱 안 하면 같은 키워드 수십 번 호출
- "더 정확한 결과를 위해" `maxResults=50` + 여러 페이지 = 한 키워드당 200~500 units
- 영상 상세(조회수)는 `videos.list`(1 unit/50개)인데 헷갈려서 `search.list`로 다시 호출

**How to avoid:**
- **호출당 비용 상수 테이블화**: `QUOTA_COST = {"search.list": 100, "videos.list": 1, "channels.list": 1}` 모듈 상단 명시
- **로컬 카운터**: 매 호출 전후로 누적 units 로깅 + 8,000 도달 시 hard stop
- **2단계 쿼리 분리**: `search.list`는 videoId만 받기 → `videos.list`로 조회수/통계 일괄(50개 batch)
- **24h 디스크 캐시**: `cache/youtube/{keyword_hash}.json` — 같은 키워드 24h 내 재호출 차단
- **개발 모드 모킹**: 단위 테스트는 fixture JSON 사용, 절대 실 API 호출 금지

**Warning signs:**
- `quotaExceeded` 에러는 이미 늦음 — 그 전에 일일 누적 units 그래프를 매일 확인
- 동일 keyword가 캐시 로그에 2회 이상 찍힘 (캐시 키 버그)

**Phase to address:** Phase 4 (YouTube 검증) — 첫 호출 코드 작성 시점부터 카운터+캐시 동시 도입

---

### Pitfall 4: 표본 작은 시계열에서 "가속도(2차 미분)"를 시그널로 오인

**What goes wrong:**
PROJECT.md 스코어링이 "1차 미분 + 2차 미분"을 명시. 4주(28개 데이터 포인트, daily 기준) 시계열의 2차 미분은 **노이즈가 시그널을 압도**한다. 예: 베이스라인 검색량이 10인 키워드가 한 주 11→13→11→14면 "가속도 양수!"인데 실은 측정 노이즈. 픽 추천이 노이즈로 오염되면 도구 신뢰도가 즉사한다.

**Why it happens:**
- 미분은 노이즈 증폭기다 (1차에서 SNR 절반, 2차에서 또 절반)
- pytrends 정규화 자체가 비선형 → 미분이 더 왜곡
- "수학적으로 멋있는 지표" 매력에 끌려 실측 노이즈를 무시

**How to avoid:**
- **사전 스무딩**: 7일 이동평균 → 그 위에서 미분 (Savitzky-Golay 필터도 옵션)
- **최소 절대값 게이트**: 12주 평균 검색량 < threshold(예: 정규화 30 또는 YouTube 검색결과 수 50) 키워드는 가속도 무시
- **신뢰구간**: 가속도 점수에 ±σ 표시, σ보다 작으면 "0으로 취급"
- **첫 8주는 2차 미분 비활성화**: 데이터 누적 전엔 1차 미분(주간 변화율)만 노출

**Warning signs:**
- top 픽이 매일 완전히 바뀐다 (안정적 추세가 아니라 노이즈 정렬)
- 가속도 1위 키워드를 클릭해 12주 그래프 보면 거의 평평함

**Phase to address:** Phase 3 (트렌드 스코어링) — 스무딩+게이트는 점수 함수 v1부터 필수

---

### Pitfall 5: 시즌성 보정에 작년 데이터 부재 → 가짜 시즌 신호

**What goes wrong:**
"환절기·신년 다이어트 등 시즌성 강함"인데 작년 동기 데이터가 없으면 "올해 9월 +40%"가 신규 트렌드인지 매년 9월 일어나는 일인지 구분 불가. 더 나쁜 건 짧은 데이터로 억지 보정을 시도해 **계절성을 신호로 오인 → 매년 같은 키워드만 반복 추천**.

**Why it happens:**
- "스코어링 공식에 시즌성 보정"이 명시돼 있어 무리하게 구현하려 함
- pytrends가 5년치를 돌려주긴 하지만 정규화 윈도우가 다르므로 그대로 못 씀
- statsmodels STL 등 분해 라이브러리 호출 = 정상이라 착각, 실제로는 표본 부족

**How to avoid:**
- **첫 12개월은 시즌성 보정 OFF**: PROJECT.md Risks에 이미 명시, 코드에 `ENABLE_SEASONALITY = False` 플래그로 강제
- **pytrends 5년 윈도우 활용**: 보정 활성화 전에는 자체 스냅샷 대신 pytrends 5년 데이터를 시즌성 베이스라인으로(앵커 키워드로 정규화)
- **시즌 캘린더 화이트리스트**: 환절기(3월/9월), 신년(1월), 명절(설/추석) 등 알려진 시즌은 별도 태그로 표시 → 점수 보정 대신 사용자에게 "시즌 키워드" 라벨만 노출
- **보정 활성화는 명시적 milestone**: "2026-09-01 이후 자동 활성화" 식 ON 시점을 코드에 박지 말고, 사용자가 데이터 충분성 확인 후 수동 활성화

**Warning signs:**
- 작년 9월 데이터가 0 또는 동일값 반복인데 보정 계수 ≠ 1.0
- top 픽이 작년 9월 픽과 80% 이상 일치

**Phase to address:** Phase 3 — 보정 함수는 stub만 두고 첫 1년은 미사용. Phase 7(반복 운영)에서 활성화 검토

---

### Pitfall 6: "리뷰수 증가율"로 어뷰징 vs 진짜 인기 구분 시도의 함정

**What goes wrong:**
PROJECT.md Active 요구사항: "리뷰수 증가 체크로 인위적 트래픽 판별". 그런데 어뷰저는 정확히 자연 성장 곡선을 모방한다. 단일 지표(리뷰 증가율)로 판별 시도하면 **실제 바이럴 키워드를 어뷰징으로 오판해서 버리는** 경우가 더 흔함 (false negative). 이 도메인의 핵심 가치 = "구매 따라오는 키워드"인데 진짜 핫한 걸 걸러내면 도구 자체가 무용.

**Why it happens:**
- "구분 가능하다"는 가정 자체가 약함 — 실제로는 다중 신호 + 인간 판단 필요
- 임계값(예: "1주 +50% = 어뷰징")은 도메인 지식 없이는 자의적
- 정상 바이럴(방송 노출, 인플루언서 언급)도 똑같이 +50% 찍음

**How to avoid:**
- **판별 대신 라벨링**: "어뷰징/정상" 분류 대신 "급증 사유 후보" 표시 (방송/인플/공식 마케팅/불명)
- **다중 신호 교차**: 리뷰 증가 + YouTube 검색결과 수 + 구글 트렌드 셋 다 같이 오르면 진짜, 리뷰만 오르면 의심
- **상품 분산도**: 같은 키워드 베스트 페이지에서 1~3개 상품에만 리뷰 폭증이면 어뷰징 의심, 전반 분산이면 진짜
- **시간대 패턴**: 리뷰가 새벽 2~4시 집중이면 봇 의심 (구매자 행동 데이터)
- **사용자 결정권 유지**: 자동 필터링 하지 말고 "의심 플래그"만, 픽 결정은 사람

**Warning signs:**
- "어뷰징 필터" 적용 후 추천 키워드가 모두 평범한 베스트셀러 (= 진짜 신흥 트렌드는 다 걸러진 것)
- 같은 키워드를 며칠 뒤 보면 자연스러운 영상 시리즈가 올라옴 → 어뷰징 오판이었음

**Phase to address:** Phase 2 (리뷰 수집) + Phase 5 (UI 라벨링) — 자동 판별 기능은 만들지 말고 신호만 노출

---

### Pitfall 7: 한글 키워드 정규화 부재 → 동일 키워드 분리 추적

**What goes wrong:**
"오메가3" / "오메가-3" / "오메가 3" / "Omega3" / "오메가쓰리"가 5개의 다른 키워드로 추적된다. 시계열은 토막나고 점수는 분산되며, "급상승" 알림이 5번 따로 뜬다. 더 나쁜 건 "루테인 지아잔틴" vs "루테인지아잔틴" 같은 띄어쓰기 변형.

**Why it happens:**
- 단순 string equality로 키워드 dedup
- 한글은 소문자화·trim만으론 부족 (자모 분리, 호환자모 vs 완성형 NFC/NFD)
- 영문/한글 혼용 표기는 도메인 표준이 없음

**How to avoid:**
- **NFC 정규화 필수**: `unicodedata.normalize("NFC", kw)` 모든 입력 단계에서
- **canonical key**: 공백/하이픈/숫자 표기 통일 후 lowercase → 그것을 storage key로, 원문은 별도 보관
- **수동 동의어 사전**: `synonyms.json`에 "오메가3" ← ["omega3", "오메가쓰리", ...] 매핑, 사용자가 픽 시 머지
- **형태소 분석은 over-kill**: KoNLPy/Mecab 도입은 1인 도구에 부담. 정규화 + 수동 사전이 ROI 최고
- **브랜드명 화이트리스트**: "센트룸", "GNC" 같은 브랜드는 일반명사화 금지(별도 태그)

**Warning signs:**
- top 20에 같은 의미의 키워드 변형 2~3개 동시 등장
- 시계열 그래프가 어느 날 급락 후 다른 변형이 급등 (사실은 표기 변경)

**Phase to address:** Phase 2 (스크래퍼 출력 정규화) — 첫 저장 전 정규화 파이프 필수

---

### Pitfall 8: 1인 로컬 도구의 over-engineering (DB·인증·모듈화)

**What goes wrong:**
"나중을 위해" PostgreSQL + Alembic 마이그레이션, FastAPI + JWT, 클린 아키텍처 4계층… 깔다 보면 키워드 1개도 못 발굴한 채 인프라만 1주 소요. PROJECT.md가 명시: "텍스트 파일로 충분, 1인용 로컬".

**Why it happens:**
- "나중에 SaaS화할 수도" 환상
- 기술 호기심 + 새 라이브러리 학습 욕구
- "DB 없으면 프로페셔널해 보이지 않는다" 자기검열

**How to avoid:**
- **하드 룰**: MVP까진 SQLite도 금지. CSV/JSON Lines + pandas로 시작
- **단일 파일부터**: `keyword_hunter.py` 한 파일 → 동작하면 그 다음에 분리
- **Streamlit 한 페이지**: 라우팅·상태관리 라이브러리 도입 금지, `st.session_state`로 충분
- **테스트 최소주의**: 외부 의존(스크래퍼·API) 부분만 단위 테스트, UI는 수동
- **인증은 절대 금지**: 로컬 도구에 로그인 만들지 말 것 (위험 신호)

**Warning signs:**
- `requirements.txt`에 alembic·sqlalchemy·fastapi·uvicorn·pydantic·pytest-asyncio… 있음
- 폴더 구조에 `domain/`, `infrastructure/`, `application/` 등 DDD 흔적
- 첫 키워드 발굴까지 3일 이상 걸림

**Phase to address:** Phase 1 (스캐폴딩) — "하지 말 것" 리스트를 README에 박기. 매 phase 종료 시 `wc -l *.py` 점검

---

### Pitfall 9: 데이터 무결성 — 실패한 수집을 0/빈배열로 기록

**What goes wrong:**
스크래핑 실패 → 빈 배열 저장 → 시계열 분석에서 "그날 검색량 0"으로 해석 → 다음날 정상 복구되면 "+∞% 급등!"으로 오탐. 시즌성 보정·가속도 계산 모두 오염.

**Why it happens:**
- 예외 처리 시 `except: return []` 같은 swallow 패턴
- 데이터 모델이 nullable 미지원 (CSV 빈 셀 = 0인지 null인지 모호)
- "빈 배열도 데이터다" 잘못된 직관

**How to avoid:**
- **3-state 명시**: `success` / `partial` / `failed` 컬럼 별도 저장. 실패는 0이 아니라 status=failed + value=null(JSON null, CSV 빈 셀과 구분 위해 JSONL 권장)
- **분석 단계에서 null 명시 처리**: `df.dropna()` vs `fillna(0)` 결정을 명시적으로, 자동 0 변환 금지
- **수집 메타데이터**: 매 스냅샷에 `collected_at`, `http_status`, `result_count`, `error_msg` 동봉
- **재시도 정책**: 실패 시 같은 날 1시간 후 재시도, 그래도 실패면 status=failed로 확정 (다음날 시도 X)

**Warning signs:**
- 시계열 그래프에 단발성 0 → 다음날 정상값 (실패 흔적)
- "오늘 신규 키워드 ∞개" 같은 알림

**Phase to address:** Phase 1 (저장 스키마 설계) — JSONL + status 컬럼 처음부터

---

### Pitfall 10: 법적·약관 리스크 (네이버 ToS, pytrends 비공식)

**What goes wrong:**
- 네이버 이용약관: 자동화된 수집 명시적 금지 조항 존재. 개인 사용·소량이면 실무상 문제 적지만 IP 차단·계정 정지 가능, 상업적 재배포 시 법적 위험
- pytrends는 비공식 — Google이 임의로 차단해도 보상 없음
- YouTube Data API ToS: 데이터 30일 이상 보관 시 갱신 의무 등 조항 있음

**Why it happens:**
- "개인 사용은 괜찮겠지" 안일함이 SaaS화·블로그 공개 시점에 폭발
- 수집 데이터 무한 보관 (YouTube ToS 위반)
- robots.txt 미확인

**How to avoid:**
- **개인 사용 한정 명시**: README 상단에 "개인 연구·콘텐츠 기획 보조 용도, 데이터 재배포·SaaS화 금지" 박기
- **요청률 제한**: 네이버 1회/일, pytrends 5초 이상 간격, YouTube는 쿼터로 자연 제한
- **User-Agent 정직하게**: 일반 브라우저 UA 흉내내되, 분당 수십 요청 같은 봇 패턴은 금지
- **YouTube 데이터 TTL**: 30일 자동 만료 또는 재호출로 갱신
- **robots.txt 1회 확인**: 차단 명시 시 해당 경로 우회/포기
- **공개 시 재검토**: 만약 GitHub public repo로 올릴 경우 스크래핑 코드를 README에서 "예시" 처리, 실 셀렉터는 비공개

**Warning signs:**
- 네이버에서 갑자기 CAPTCHA 페이지 반환 (= 이미 의심받는 중)
- pytrends 429 빈발

**Phase to address:** Phase 1 (README + 정책) + Phase 2 (요청률 제한 구현)

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| 셀렉터를 코드에 하드코딩 | 빠른 첫 동작 | 네이버 배포 시마다 코드 패치 | MVP까지 OK, Phase 2 후 별도 `selectors.yaml`로 분리 |
| 실패 시 `except: pass` | 자동 실행 안 멈춤 | 데이터 silent corruption | NEVER (status 컬럼으로 항상 명시) |
| 정규화·동의어 사전 수동 빌드 | LLM/형태소 분석 회피 | 신규 키워드 누적 시 유지보수 | 항상 OK (1인 도구 ROI 최적) |
| 모든 키워드 한 번의 pytrends 호출에 욱여넣기 | 호출 수 절감 | 5개 한도 위반·재정규화 무시 | NEVER |
| 로컬 cron 대신 수동 실행 | 셋업 0 | 잊으면 데이터 누락 | MVP 가능, 첫 1주 후 launchd/cron 필수 |
| YouTube 결과 무한 캐시 | 쿼터 절약 | 오래된 조회수 = 가짜 추세 | 24h TTL은 OK, 그 이상은 ToS 위반도 됨 |
| Streamlit `st.cache_data` 기본 설정 | 리렌더 빠름 | 데이터 갱신 안 보임 | TTL 명시 필수 (`ttl=300`) |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Playwright | `page.goto()` 직후 셀렉터 조회 | `page.wait_for_selector(..., state="visible", timeout=15s)` + 네트워크 idle |
| Playwright | headless=True 기본 사용 | 네이버는 headless 감지함. `headless=False` + `--disable-blink-features=AutomationControlled` |
| pytrends | 매 키워드 새 `TrendReq()` 인스턴스 | 단일 인스턴스 재사용 + 5초 sleep, 429 시 exp backoff |
| pytrends | `geo=""` 기본값 (전세계) | 항상 `geo="KR"` 명시 |
| pytrends | `timeframe="today 5-y"` 후 가속도 | 너무 거친 해상도. `"today 3-m"`(daily) 권장 |
| YouTube API | `search.list`로 통계까지 받으려 함 | search→videoIds, 그 다음 `videos.list(part="statistics,snippet")` 50개 batch |
| YouTube API | `regionCode` 미지정 | `regionCode="KR"`, `relevanceLanguage="ko"` 동시 지정 |
| YouTube API | API 키를 코드에 하드코딩 | `.env` + `python-dotenv`, `.gitignore` 즉시 |
| Streamlit | DataFrame 매 리렌더마다 재계산 | `@st.cache_data(ttl=...)` 명시적 |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| 매일 누적 JSONL을 매번 전체 read | UI 클릭 시 1초+ 지연 | 월별 파일 분할 + parquet 캐시 | 6개월 후 (~180일 × 20개 = 3,600행)는 괜찮지만 1년 후 일별 raw HTML 같이 보관 시 느려짐 |
| Playwright 세션을 매 호출마다 launch | 30초+ overhead | persistent context 또는 단일 프로세스 reuse | 시드 발굴 1회/일이라 큰 문제 없음, 개발 중엔 큼 |
| pytrends 키워드 1개씩 호출 | 5개 키워드 검증에 30초+ | 5개 묶음 + 앵커 정규화 | 픽 키워드 10개 초과 시 |
| Streamlit 차트에 12주 daily(84점) × 키워드 50개 | 렌더 5초+ | 주간 다운샘플링 또는 lazy 상세 뷰 | 픽 리스트가 30개 넘으면 |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| YouTube API 키를 git commit | 쿼터 도난·과금 (API 키 자체 무료지만 rate abuse 시 계정 정지) | `.env` + `.gitignore` + 커밋 전 pre-commit hook (`detect-secrets`) |
| Playwright 다운로드 코드를 그대로 공개 repo | 네이버 ToS 위반 명시적 증거 | private repo 또는 셀렉터 비공개 |
| 수집 데이터에 본인 이메일/노션 토큰 동봉 (리포트 기능) | repo 공개 시 노출 | `.env` 분리 + 리포트 발송 모듈은 토큰 환경변수만 |
| Streamlit 로컬 서버를 0.0.0.0에 바인딩 | 같은 와이파이 사용자가 접근 | `--server.address=127.0.0.1` 강제 |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| "AI 점수 87점" 같은 단일 숫자만 표시 | 왜 높은지 모름, 신뢰 안 감 | 점수 분해 표시 (4주 추세 +X, 가속도 +Y, 시즌 보정 ×Z) |
| "급등 키워드"만 노출, 절대량 숨김 | 정규화 5→15짜리 노이즈 클릭 | 추세 옆에 12주 평균 절대값 같이 |
| YouTube 영상 리스트를 조회수로만 정렬 | 오래된 폭발 영상이 1위 | 업로드일 ≤ 90일 필터 + 조회수/일 정렬 옵션 |
| 어뷰징 의심을 자동 숨김 | 실제 바이럴 놓침 | 숨기지 말고 라벨로 |
| 매일 같은 키워드 알림 | 알림 피로 | 7일 내 동일 키워드 상승 알림은 dedup |

## "Looks Done But Isn't" Checklist

- [ ] **네이버 스크래퍼:** 실패 시 status=failed로 기록되는지 — 빈 배열이 0으로 새는지 확인
- [ ] **트렌드 점수:** 12주 그래프가 거의 평평한 키워드를 직접 클릭해 점수 sanity check
- [ ] **YouTube 호출:** 같은 키워드 두 번 클릭 시 두 번째는 캐시 히트 로그 찍히는지
- [ ] **시즌성 보정:** 첫 12개월은 OFF인지 코드 플래그 확인 (자동 ON 되지 않게)
- [ ] **키워드 정규화:** "오메가3"와 "오메가 3" 입력해 같은 시계열로 합쳐지는지
- [ ] **쿼터 카운터:** 하루 끝에 누적 units 로그 출력되는지, 8,000 hard stop 동작하는지
- [ ] **데이터 백업:** 일일 JSONL이 어디서든 사라지면 복구 가능한지 (Time Machine·Dropbox·git annex 중 1)
- [ ] **셀렉터 카나리:** "오메가3" 같은 안정 키워드가 결과에 늘 있는지 자동 체크
- [ ] **`.env` 누락:** `git ls-files | grep env` → 결과 없어야 함
- [ ] **Streamlit 바인드:** `127.0.0.1`인지 확인 (`netstat -an | grep 8501`)

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| 네이버 셀렉터 깨짐 | LOW | 덤프된 raw HTML 열어 새 셀렉터 발굴 → `selectors.yaml` 한 줄 수정 → 누락된 날짜는 null로 영구 결손 처리(소급 수집 X) |
| 네이버 IP 차단 | MEDIUM | 1) 24~72시간 대기 2) 모바일 핫스팟·VPN으로 IP 변경 3) 요청률을 1회/2일로 낮춤 4) 재발 시 robots.txt·ToS 재검토 |
| pytrends 차단 | LOW-MEDIUM | exp backoff 자동, 24h 후에도 차단이면 user-agent 변경 + 호출 간격 ≥ 30s |
| YouTube 쿼터 폭주 | LOW | 다음날 자동 리셋 (PT 자정). 그 전엔 캐시만 사용. 재발 시 키워드당 호출 수 줄이기 |
| 시계열 0/null 오염 | HIGH | 과거 분석 결과 폐기, status=failed 행을 분석에서 제외하고 재계산. 미리 status 컬럼이 있으면 LOW |
| 어뷰징 오판으로 좋은 키워드 누락 | MEDIUM | "필터 OFF" 모드 항상 제공, 사후 비교로 false positive 측정 |
| 정규화 누락으로 키워드 분산 추적 | MEDIUM | canonical key 도입 후 과거 데이터 재처리 스크립트 1회 (idempotent하게) |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| 1. 셀렉터 silent failure | Phase 2 (네이버 스크래퍼) | 일부러 잘못된 셀렉터로 실행 → status=failed + alert 동작 확인 |
| 2. pytrends 정규화 오해 | Phase 3 (트렌드 검증) | 동일 키워드를 3개/5개 묶음에 넣어 점수 변동 직접 관찰 후 문서화 |
| 3. YouTube 쿼터 폭발 | Phase 4 (YouTube 검증) | 모킹된 카운터로 10,000 초과 시도 → hard stop 발동 확인 |
| 4. 가속도 노이즈 | Phase 3 | 평평한 시계열 합성 데이터 입력 → 가속도 점수 ≈ 0 검증 |
| 5. 가짜 시즌 신호 | Phase 3 + Phase 7 | `ENABLE_SEASONALITY=False` flag 검증, 12개월 후 재검토 milestone |
| 6. 어뷰징 오판 | Phase 2 + Phase 5 | 자동 필터링 코드 부재 확인 (라벨만 존재) |
| 7. 한글 키워드 분산 | Phase 2 | "오메가3"/"오메가 3"/"Omega3" 입력 → 동일 canonical key 검증 |
| 8. Over-engineering | Phase 1 + 매 phase 종료 | `wc -l *.py` < 1,500 / `requirements.txt` < 15 패키지 |
| 9. 데이터 무결성 (null vs 0) | Phase 1 (저장 스키마) | 의도적 실패 주입 → 분석 시 null 행이 dropna로 제외 확인 |
| 10. ToS·법적 리스크 | Phase 1 (README) + Phase 2 (rate limit) | README에 사용 한정 문구 + 요청 간격 코드 상수 확인 |

## Sources

- pytrends GitHub issues (정규화 의미·rate limit 패턴): https://github.com/GeneralMills/pytrends/issues (community wisdom, MEDIUM)
- YouTube Data API v3 quota costs: https://developers.google.com/youtube/v3/determine_quota_cost (HIGH)
- Google Trends 정규화 설명 (FAQ): https://support.google.com/trends/answer/4365533 (HIGH)
- Playwright 봇 감지 우회 (community): playwright-stealth 등 (MEDIUM, 도구 자체는 권장 X — 셀렉터 다중화·정직한 UA로 충분)
- 네이버 이용약관 (자동 수집 조항): https://policy.naver.com/policy/service.html (HIGH)
- 시계열 미분 노이즈 일반론 (Savitzky-Golay 등): scipy.signal docs (HIGH)
- 한국어 NFC/NFD 정규화: Python `unicodedata` 표준 라이브러리 (HIGH)
- YouTube API ToS 데이터 보관 조항: https://developers.google.com/youtube/terms/api-services-terms-of-service (HIGH)
- 1인 프로젝트 over-engineering 경험칙: 도메인 일반론 (MEDIUM, 본 도구의 PROJECT.md 제약과 일관)

---
*Pitfalls research for: 중년 건강기능식품 키워드 헌터 (Python 1인 로컬)*
*Researched: 2026-05-10*
