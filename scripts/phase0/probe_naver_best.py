# THROWAWAY — Phase 0 SPOF 스파이크. Phase 1에서 폐기 예정.
import json
import time
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, Response

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "phase0"

CAMBOS = [
    ("diet_women50",
     "https://snxbest.naver.com/keyword/best?categoryId=50000024&sortType=KEYWORD_POPULAR&periodType=DAILY&ageType=WOMEN_50",
     "must"),
    ("diet_men50",
     "https://snxbest.naver.com/keyword/best?categoryId=50000024&sortType=KEYWORD_POPULAR&periodType=DAILY&ageType=MEN_50",
     "bonus"),
    ("health_women50",
     "https://snxbest.naver.com/keyword/best?categoryId=50000023&sortType=KEYWORD_POPULAR&periodType=DAILY&ageType=WOMEN_50",
     "bonus"),
    ("health_men50",
     "https://snxbest.naver.com/keyword/best?categoryId=50000023&sortType=KEYWORD_POPULAR&periodType=DAILY&ageType=MEN_50",
     "bonus"),
]


def probe(cambo_id: str, url: str, stealth: bool) -> bool:
    out = DATA / cambo_id
    out.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = "_stealth" if stealth else "_basic"
    captured = []

    with sync_playwright() as p:
        launch_kwargs = {"headless": False}
        if stealth:
            launch_kwargs["args"] = ["--disable-blink-features=AutomationControlled"]
        browser = p.chromium.launch(**launch_kwargs)

        ctx_kwargs = {}
        if stealth:
            ctx_kwargs.update(dict(
                viewport={"width": 1440, "height": 900},
                locale="ko-KR",
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0.0.0 Safari/537.36"
                ),
                extra_http_headers={"Accept-Language": "ko-KR,ko;q=0.9"},
            ))
        context = browser.new_context(**ctx_kwargs)
        if stealth:
            context.add_init_script(
                "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
            )
        page = context.new_page()

        def on_response(resp: Response):
            try:
                ct = resp.headers.get("content-type", "")
                if "json" not in ct:
                    return
                if "naver" not in resp.url:
                    return
                body_text = resp.text()
                captured.append({
                    "url": resp.url,
                    "status": resp.status,
                    "headers": dict(resp.headers),
                    "body": body_text[:500_000],
                })
            except Exception as e:
                captured.append({"url": resp.url, "error": str(e)})

        page.on("response", on_response)

        nav_error = None
        try:
            page.goto(url, wait_until="networkidle", timeout=30_000)
            time.sleep(2)
            try:
                page.wait_for_load_state("networkidle", timeout=10_000)
            except Exception:
                pass
        except Exception as e:
            nav_error = str(e)

        try:
            html = page.content()
        except Exception as e:
            html = f"<!-- page.content() failed: {e} -->"
        (out / f"{ts}{suffix}.html").write_text(html, encoding="utf-8")

        try:
            page.screenshot(path=str(out / f"{ts}{suffix}.png"), full_page=True)
        except Exception as e:
            (out / f"{ts}{suffix}.screenshot_error.txt").write_text(str(e))

        (out / f"{ts}{suffix}.responses.json").write_text(
            json.dumps(captured, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (out / f"{ts}{suffix}.meta.json").write_text(
            json.dumps({
                "cambo": cambo_id,
                "url": url,
                "stealth": stealth,
                "timestamp": ts,
                "user_agent": ctx_kwargs.get("user_agent"),
                "nav_error": nav_error,
                "n_json_responses": len(captured),
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        browser.close()

    blob = html + json.dumps(captured, ensure_ascii=False)
    likely_keywords = any(k in blob for k in ["오메가", "루테인", "다이어트", "콜라겐", "유산균", "프로폴리스", "비타민"])
    likely_reviews = any(k in blob for k in ["reviewCount", "리뷰", "리뷰수"])
    print(f"[{cambo_id}/{suffix}] keywords_seen={likely_keywords} reviews_seen={likely_reviews} json_resps={len(captured)}")
    return likely_keywords and likely_reviews


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    overall = {}
    for cambo_id, url, prio in CAMBOS:
        print(f"=== {cambo_id} ({prio}) ===")
        ok = probe(cambo_id, url, stealth=False)
        if not ok:
            print(f"[{cambo_id}] basic 실패 → stealth 재시도")
            ok = probe(cambo_id, url, stealth=True)
        overall[cambo_id] = ok
        if cambo_id == "diet_women50" and not ok:
            print("⚠️ 필수 캠브 실패 — 보너스 캠브는 시도하되 결과는 STOP-후-보고로 처리")
    print("FINAL:", overall)


if __name__ == "__main__":
    main()
