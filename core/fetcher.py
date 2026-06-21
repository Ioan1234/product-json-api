from playwright.async_api import async_playwright

async def fetch_html(url: str, timeout_ms: int = 15000) -> str:
    """
    Render a JS-heavy page and return final HTML.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (compatible; ProductJSONBot/1.0)",
            viewport={"width": 1280, "height": 800},
        )
        page = await context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            # Give SPA frameworks time to hydrate
            await page.wait_for_load_state("networkidle", timeout=timeout_ms)
            html = await page.content()
        finally:
            await browser.close()
    return html