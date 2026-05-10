# YouTube 구매전환 키워드 헌터

중년 건강기능식품·영양제 유튜브 채널을 위한 1인용 키워드 발굴·검증 도구. 네이버 스마트스토어 베스트 + 데이터랩 쇼핑인사이트를 매일 자동 수집하고, 스코어링·라벨링으로 콘텐츠 후보를 추천합니다.

## 빠른 시작

```bash
# 1) 의존성 설치 (uv 자동 사용)
uv sync

# 2) 한 번 수집해보기
uv run python scripts/collect_daily.py

# 3) 대시보드 띄우기
uv run streamlit run src/khunter/ui/app.py --server.address 127.0.0.1
```

## 자동 수집 (매일 09:00 KST)

```bash
# 설치
./scripts/install_launchd.sh install

# 상태 확인
./scripts/install_launchd.sh status

# 즉시 1회 실행 (디버깅)
./scripts/install_launchd.sh test

# 제거
./scripts/install_launchd.sh uninstall
```

설치 후 매일 09:00 KST에 자동으로 8개 캠브를 수집합니다 (네이버 스마트스토어 4 + 데이터랩 4).
실패 시 macOS notification으로 알림이 뜹니다. 상세 로그는 `data/logs/launchd.{out,err}`에 누적됩니다.

## 데이터 위치

| 경로 | 내용 |
|------|------|
| `data/raw/<source>/YYYY-MM-DD.json` | 원본 API 응답 (소스별 폴더) |
| `data/processed/naver_daily.csv` | 키워드 long-format 시계열 |
| `data/processed/reviews_daily.csv` | 리뷰수 long-format 시계열 |
| `data/processed/trends_daily.csv` | Google Trends (수집 가능 시) |
| `data/cache/<source>/<hash>.json` | 6h TTL 디스크 캐시 |
| `data/logs/collect.log` | 일별 수집 요약 로그 |
| `data/logs/launchd.{out,err}` | launchd 자동 실행 로그 |

## 설정 튜닝

`config/weights.yaml`에서 점수 가중치·임계값·어뷰징 룰을 즉시 조정할 수 있습니다 (Streamlit 새로고침으로 반영).

## 테스트

```bash
uv run pytest tests/ -q
```

## 스코프

- v1: 네이버 스마트스토어 + 데이터랩 + 점수 + 추천 + 어뷰징 라벨 + Streamlit
- v1.x: YouTube 수동 검증, 주간 리포트, 시즌성 보정 자동 활성화
- v2: LLM 콘텐츠 앵글, 댓글 분석, 카테고리 확장
