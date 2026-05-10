# State: YouTube 구매전환 키워드 헌터

**Last updated:** 2026-05-10

## Project Reference

**Core Value:** 구매 전환이 따라오는 신흥 트렌드 키워드를, 콘텐츠를 만들기 전에 미리 검증할 수 있어야 한다.

**Current Focus:** Phase 0 — SPOF 사전 검증 (반나절). 네이버 베스트의 셀렉터/엔드포인트를 식별하고 raw 응답을 1회 디스크에 저장하는 de-risking 스파이크. 이게 막히면 전체 계획 재설계. Phase 1 이후의 모든 작업은 이 결과에 의존한다.

## Current Position

- **Milestone:** v1 MVP
- **Phase:** 0 — SPOF 사전 검증 (반나절)
- **Plan:** Not yet planned (run `/gsd-plan-phase 0`)
- **Status:** Roadmap revised (7-phase 구조), awaiting Phase 0 plan
- **Progress:** [░░░░░░░░░░] 0/7 phases complete

## Performance Metrics

- v1 requirements: 38
- Phases: 7 (Phase 0 SPOF 스파이크 + Phase 1~6 v1 MVP 빌드)
- Coverage: 100% (38/38 v1 REQ-IDs mapped to Phase 1~6)
- Code budget (target): < 1,500 LOC for v1 MVP

## Accumulated Context

### Key Decisions

- **Phase 0 추가 (재구조화):** SPOF인 네이버 스크래핑을 반나절짜리 사전 검증 스파이크로 분리. 셀렉터/엔드포인트 식별 + raw 저장만 수행, 파싱은 Phase 1로 미룸. 막히면 전체 계획 재설계.
- **MVP 모드 — vertical slice 우선:** Phase 1에서 네이버+파싱+repository+최소 Streamlit까지 묶어 사용자가 즉시 동작 결과를 본다 ("오늘의 네이버 top 20"이 화면에 뜬다).
- **위험 우선 배치:** SPOF(Phase 0), HIGH risk pytrends/스코어링(Phase 3), MED risk YouTube 쿼터(Phase 5), LOW risk 자동화(Phase 6).
- **자동화는 마지막:** Phase 6에서 launchd plist + `python -m collect` CLI — 그 전까지는 수동 실행.
- **Stack 확정:** Python 3.12 + uv + Playwright 1.59 (Phase 0,1) + pytrends-modern (Phase 3) + google-api-python-client (Phase 5) + Streamlit + Plotly + APScheduler/launchd (Phase 6) + CSV/JSONL 저장. SQLite/SQLAlchemy/FastAPI 금지.
- **시즌성 보정 OFF:** ENABLE_SEASONALITY=False 플래그 강제, 1년 데이터 누적 후 수동 활성화 검토 (SCORE-07은 v1.x).
- **스코어 인터페이스 동결 시점:** Phase 3에서 가중치 `config.yaml` 분리 + 스코어 컬럼 스키마(source, raw_score, normalized_score) 확정.

### TODOs

- [ ] Run `/gsd-plan-phase 0` to plan SPOF 사전 검증 spike
- [ ] Phase 0 결과 기반으로 selectors.yaml 분리 시점 결정 (Phase 1 또는 Phase 2)

### Blockers

- None

### Open Questions

- 네이버 베스트 안티봇 강도 (Phase 0 실측 후 결정 — 막히면 fallback 시드 검토)
- pytrends 정규화 전략: 순위 기반 vs 정규화 점수 (Phase 3에서 문서화하며 결정)
- launchd vs APScheduler 단일화 시점 (Phase 6 운영 1주 후 검토)
- 리뷰수 어뷰징 임계값 (Phase 4 며칠치 sanity check 후 튜닝, 운영 1~2개월 후 재조정)

## Session Continuity

**Last session:** Roadmap revised — 7-phase 구조 (Phase 0 SPOF 스파이크 추가) (2026-05-10)
**Next session:** `/gsd-plan-phase 0` — Phase 0 SPOF 사전 검증 plan

---
*State initialized: 2026-05-10*
*Revised: 2026-05-10 — Phase 0 추가, current focus를 Phase 0으로 이동*
