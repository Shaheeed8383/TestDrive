"""Verify actual private report on td-tiddly without provider calls."""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch()
    t=b.new_page()
    t.set_default_timeout(8000)
    t.goto('http://localhost:8181/')
    t.wait_for_function("document.querySelector('#connections')?.textContent.includes('Pinecone')")
    print(t.locator('#connections').inner_text())
    assert t.locator('#selection option').count()==3
    assert t.locator('td button').count()==15
    print('Report UI ready')
    b.close()
