import asyncio
import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "backend" / ".env")
BASE_URL = os.getenv("ARTMIND_FRONTEND_URL", "http://127.0.0.1:5173")
USERNAME = os.getenv("ARTMIND_E2E_USERNAME", "")
PASSWORD = os.getenv("ARTMIND_E2E_PASSWORD", "")
OUTPUT_DIR = Path(os.getenv("ARTMIND_E2E_OUTPUT_DIR", str(Path(tempfile.gettempdir()) / "artmind-e2e")))

async def main():
    if not USERNAME or not PASSWORD:
        raise SystemExit("Set ARTMIND_E2E_USERNAME and ARTMIND_E2E_PASSWORD locally before running this script.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":1440,"height":900})
        errs=[]
        pg.on("pageerror", lambda e: errs.append("PAGEERROR "+str(e)))
        pg.on("response", lambda r: errs.append(f"HTTP {r.status} {r.url}") if r.status>=400 and "fonts" not in r.url else None)
        # login
        await pg.goto(BASE_URL+"/login"); await pg.fill("#identifier", USERNAME); await pg.fill("#password", PASSWORD)
        await pg.click("button:has-text('Sign in')"); await pg.wait_for_url("**/dashboard", timeout=8000)
        await pg.wait_for_timeout(1500); await pg.screenshot(path=str(OUTPUT_DIR / "shot_dash.png"), full_page=True)
        # search
        await pg.goto(BASE_URL+"/search?q=watercolor+landscape+paintings"); await pg.wait_for_timeout(1200)
        print("search cards:", await pg.locator("a[href^='/artwork/']").count())
        # detail + favourite
        await pg.goto(BASE_URL+"/artwork/3"); await pg.wait_for_timeout(1500)
        await pg.click("button[aria-pressed]:has-text('avourites')"); await pg.wait_for_timeout(600)
        print("fav label:", await pg.locator("button[aria-pressed]").first.inner_text())
        await pg.screenshot(path=str(OUTPUT_DIR / "shot_detail.png"), full_page=True)
        # assistant
        await pg.goto(BASE_URL+"/assistant?q=Show+me+abstract+paintings+with+blue+tones"); await pg.wait_for_timeout(2500)
        print("assistant bubbles:", await pg.locator("p.whitespace-pre-line").count())
        await pg.screenshot(path=str(OUTPUT_DIR / "shot_assistant.png"))
        # recognition upload
        await pg.goto(BASE_URL+"/recognition")
        await pg.set_input_files("input[type=file]", str(ROOT / "backend" / "media" / "artworks" / "cobalt-drift.jpg"))
        await pg.click("button:has-text('Analyse painting')"); await pg.wait_for_selector("text=Similar paintings in the gallery", timeout=15000)
        await pg.screenshot(path=str(OUTPUT_DIR / "shot_recog.png"), full_page=True)
        # mobile gallery
        m = await b.new_page(viewport={"width":390,"height":800})
        await m.goto(BASE_URL+"/gallery"); await m.wait_for_timeout(1500)
        print("mobile h-scroll:", await m.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
        await m.screenshot(path=str(OUTPUT_DIR / "shot_mobile.png"))
        print("issues:", [e for e in errs if "favicon" not in e][:8])
        await b.close()
asyncio.run(main())
