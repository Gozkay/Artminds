import asyncio
from playwright.async_api import async_playwright
B="http://127.0.0.1:5173"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":1440,"height":900})
        errs=[]
        pg.on("pageerror", lambda e: errs.append("PAGEERROR "+str(e)))
        pg.on("response", lambda r: errs.append(f"HTTP {r.status} {r.url}") if r.status>=400 and "fonts" not in r.url else None)
        # login
        await pg.goto(B+"/login"); await pg.fill("#identifier","demo"); await pg.fill("#password","ArtMind@2026")
        await pg.click("button:has-text('Sign in')"); await pg.wait_for_url("**/dashboard", timeout=8000)
        await pg.wait_for_timeout(1500); await pg.screenshot(path="/home/claude/shot_dash.png", full_page=True)
        # search
        await pg.goto(B+"/search?q=watercolor+landscape+paintings"); await pg.wait_for_timeout(1200)
        print("search cards:", await pg.locator("a[href^='/artwork/']").count())
        # detail + favourite
        await pg.goto(B+"/artwork/3"); await pg.wait_for_timeout(1500)
        await pg.click("button[aria-pressed]:has-text('avourites')"); await pg.wait_for_timeout(600)
        print("fav label:", await pg.locator("button[aria-pressed]").first.inner_text())
        await pg.screenshot(path="/home/claude/shot_detail.png", full_page=True)
        # assistant
        await pg.goto(B+"/assistant?q=Show+me+abstract+paintings+with+blue+tones"); await pg.wait_for_timeout(2500)
        print("assistant bubbles:", await pg.locator("p.whitespace-pre-line").count())
        await pg.screenshot(path="/home/claude/shot_assistant.png")
        # recognition upload
        await pg.goto(B+"/recognition")
        await pg.set_input_files("input[type=file]", "/home/claude/artmind/backend/media/artworks/cobalt-drift.jpg")
        await pg.click("button:has-text('Analyse painting')"); await pg.wait_for_selector("text=Similar paintings in the gallery", timeout=15000)
        await pg.screenshot(path="/home/claude/shot_recog.png", full_page=True)
        # mobile gallery
        m = await b.new_page(viewport={"width":390,"height":800})
        await m.goto(B+"/gallery"); await m.wait_for_timeout(1500)
        print("mobile h-scroll:", await m.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
        await m.screenshot(path="/home/claude/shot_mobile.png")
        print("issues:", [e for e in errs if "favicon" not in e][:8])
        await b.close()
asyncio.run(main())
