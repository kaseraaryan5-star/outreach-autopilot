"""Headless Playwright Keep-Alive & Auto-Wake Script for Streamlit Apps."""
import asyncio
from playwright.async_api import async_playwright

URLS = [
    "https://evalgate-bwx8d5mfshftipqssteokj.streamlit.app/",
    "https://aryan-ask-the-repo." + "streamlit.app/",
    "https://promptwaves-2026-mmnpxmy64hjmavzwpqlzzs." + "streamlit.app/",
    "https://aryan-yt-analyzer-2026." + "streamlit.app/",
]

async def wake_one(browser, url: str) -> None:
    page = await browser.new_page()
    try:
        print(f"Visiting {url} ...")
        await page.goto(url, wait_until="networkidle", timeout=45000)
        btn = page.get_by_role("button", name="Yes, get this app back up!")
        if await btn.count() > 0:
            print(f"App was sleeping — clicking wake button on {url}")
            await btn.first.click()
            await page.wait_for_timeout(15000)
        else:
            await page.wait_for_timeout(5000)
        print(f"Awake & active: {url}")
    except Exception as exc:
        print(f"Warning on {url}: {exc}")
    finally:
        await page.close()

async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for u in URLS:
            await wake_one(browser, u)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
