from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/opt/google/chrome/chrome', headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1600,'height':1800}, device_scale_factor=1)
    page.goto('http://localhost:8501', wait_until='networkidle')
    page.get_by_text('fixture', exact=True).click()
    page.get_by_role('tab', name='Reviewer dashboard', exact=True).click()
    page.get_by_text('Override audit trail', exact=True).wait_for()
    page.screenshot(path='artifacts/dashboard.png', full_page=True)
    print('Screenshot saved; title=', page.title())
    print('Errors=', page.locator('[data-testid="stException"]').all_text_contents())
    browser.close()
