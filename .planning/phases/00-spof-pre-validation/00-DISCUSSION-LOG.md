# Phase 0 Discussion Log

**Date:** 2026-05-10
**Phase:** 0 — SPOF 사전 검증

## Areas Presented

| Area | Selected by user |
|------|------------------|
| 수집 경로 우선순위 | No (Claude 재량) |
| 원본 저장 포맷 | No (Claude 재량) |
| 성공 판정 기준 | **Yes** |
| 차단 시 fallback 범위 | No (Claude 재량) |

## Discussion: 성공 판정 기준

### Q1. 최소선
- Options: (1) 키워드 텍스트 20개만 / (2) 키워드+순위+조회수 / (3) 키워드+리뷰수까지
- **Selected:** 키워드+순위+리뷰수
- Note: Phase 4 SIGNAL-01 자료가 같은 페이지에 노출되는지를 Phase 0에서 함께 확인

### Q2. 검증 캠브 수
- Options: 1개 / 2개 / 4개(카테고리×연령)
- **Selected:** 4개 (카테고리 2 × 연령 2)

### Q3. 부분성공 정책
- Options: 1개라도 되면 OK / 필수 캠브 하나는 무조건 / 시간 초과 시 STOP
- **Selected:** 필수 캠브 하나는 무조건 (= 다이어트식품+50대 여성)

### Q4. 결과물
- Options: raw + 요약노트 / raw + Phase 1 재설계 제안 / raw만
- **Selected:** raw + 1장 요약노트(끝)

## Claude's Discretion (사용자 패스 영역)

- **수집 경로:** Network JSON API 우선 탐색 → 실패 시 Playwright DOM 파싱
- **저장 포맷:** rendered HTML + JSON 응답 + 스크린샷 + 헤더 메모 모두 보존
- **차단 fallback:** 기본 Playwright 1회 + stealth options 1회까지. 그 이상은 스코프 외, STOP 후 보고

## Deferred Ideas

(없음)
