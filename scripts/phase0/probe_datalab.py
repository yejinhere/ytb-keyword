# THROWAWAY — Phase 2 시작 전 datalab.naver.com 인기검색어 API 흔적 탐색.
import json
import time
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, Response

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "phase0" / "datalab_probe"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://datalab.naver.com/shoppingInsight/sCategory.naver"


def probe():
    captured = []
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(locale="ko-KR")
        page = ctx.new_page()

        def on_response(r: Response):
            try:
                if "naver" not in r.url:
                    return
                ct = r.headers.get("content-type", "")
                # JSON or HTML form post results
                body = r.text() if r.request.method in ("POST", "GET") else None
                captured.append({
                    "method": r.request.method,
                    "url": r.url,
                    "status": r.status,
                    "request_post_data": r.request.post_data,
                    "headers": dict(r.headers),
                    "body": (body or "")[:200_000],
                })
            except Exception as e:
                captured.append({"url": r.url, "error": str(e)})

        page.on("response", on_response)
        page.goto(URL, wait_until="networkidle", timeout=30_000)
        time.sleep(2)

        # 첫 진입은 카테고리 선택 안 된 빈 페이지일 수 있음.
        # 식품 카테고리 (cid=50000006) 클릭 후 인기검색어 영역 클릭 시뮬레이션.
        # 하지만 정확한 selector를 모르니 일단 페이지 자체를 그대로 dump.
        # 그리고 직접 API URL에 POST를 시도해서 어떤 응답이 오는지 본다.
        try:
            api_resp = page.request.post(
                "https://datalab.naver.com/shoppingInsight/getKeywordRank.naver",
                form={
                    "cid": "50000023",  # 건강식품
                    "timeUnit": "date",
                    "startDate": "2026-04-01",
                    "endDate": "2026-05-01",
                    "age": "50",
                    "gender": "f",
                    "device": "",
                    "page": "1",
                    "count": "20",
                },
            )
            print(f"direct POST status={api_resp.status}")
            (OUT / f"{ts}_direct_post.json").write_text(
                json.dumps({
                    "status": api_resp.status,
                    "headers": dict(api_resp.headers),
                    "body": api_resp.text()[:50_000],
                }, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            print(f"direct POST failed: {e}")

        html = page.content()
        (OUT / f"{ts}.html").write_text(html, encoding="utf-8")
        page.screenshot(path=str(OUT / f"{ts}.png"), full_page=True)
        (OUT / f"{ts}.responses.json").write_text(
            json.dumps(captured, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        browser.close()

    print(f"captured {len(captured)} responses → {OUT}")


if __name__ == "__main__":
    probe()
