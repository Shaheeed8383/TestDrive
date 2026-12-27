from playwright.sync_api import sync_playwright
import os
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'))
    page=browser.new_page(viewport={'width':1360,'height':1100})
    page.goto('http://127.0.0.1:8765')
    page.set_default_timeout(3000)
    assert page.locator('td button').count()==15
    page.screenshot(path='preview.png')
    for button in page.locator('td button').all():
        button.click()
        page.wait_for_function('document.querySelector("dialog img").naturalWidth>0')
        page.keyboard.press('Escape')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.body.scrollWidth')==390
    page.locator('header button').click()
    assert page.get_by_text('Run on three Sprites').is_visible()
    for i,x in enumerate(page.locator('input').all()):x.fill(str(i+1))
    with page.expect_download() as saved:page.get_by_text('Download test plan').click()
    assert saved.value.suggested_filename=='plan.json'
    browser.close()
    print('15 screenshots, mobile width, plan export and local run control verified')
