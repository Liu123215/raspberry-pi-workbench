from pathlib import Path
from playwright.sync_api import sync_playwright
import time
import os
report={"version":"3.0","timestamp":int(time.time()),"device":{"model":"Mock Pi 5","os":"Mock OS","architecture":"aarch64","python":"3.13"},"cpu":{"percent":42.3,"cores":[{"id":"cpu0","percent":35},{"id":"cpu1","percent":None}],"frequency_mhz":1800,"temperature_c":54.7},"memory":{"total_bytes":8*1024**3,"available_bytes":6*1024**3,"swap_total_bytes":0,"swap_free_bytes":0},"storage":{"total_bytes":64*1024**3,"free_bytes":40*1024**3,"inodes_total":10000,"inodes_free":9000},"power":{"undervoltage":False,"throttled":False,"frequency_capped":False,"soft_temperature_limit":False,"historical":False},"services":[{"id":"pilens","port":8766,"state":"listening"},{"id":"llamacpp","port":8080,"state":"not_listening"},{"id":"ollama","port":11434,"state":"unknown"},{"id":"ccd","port":8091,"state":"not_listening"}],"history":[{"time":int(time.time())-300,"temperature":50,"memory_percent":20},{"time":int(time.time())-180,"temperature":51,"memory_percent":22},{"time":int(time.time())-60,"temperature":None,"memory_percent":25}]}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('WORKBENCH_BROWSER'),headless=True)
    page=browser.new_page(viewport={"width":1280,"height":800})
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    def route(r):
        url=r.request.url
        if url=='http://127.0.0.1:8092/':
            r.fulfill(body=Path('index.html').read_text(),content_type='text/html')
        elif url.endswith('/api/v3/overview'):
            r.fulfill(json=report)
        elif url.endswith('/api/v2/shortcuts'):
            r.fulfill(json=[])
        elif url.endswith('/api/tasks'):
            r.fulfill(json={"website":{},"photo":{}})
        else:
            r.fulfill(json={})
    page.route('**/*',route)
    page.goto('http://127.0.0.1:8092/')
    page.wait_for_function("document.getElementById('v3-cpu').textContent==='42.3%'")
    assert page.locator('#v3-title').inner_text()=='实时控制中心'
    assert page.locator('#v3-cores .v3-core').count()==2
    assert page.locator('#v3-chart circle').count()==5
    assert page.locator('#v3-pilens-link').get_attribute('href')=='http://127.0.0.1:8766/'
    page.locator('#language-toggle').click()
    page.wait_for_function("document.getElementById('v3-title').textContent==='Live system console'")
    assert 'Listening' in page.locator('#v3-services').inner_text()
    for width in [1280,768,390,320]:
        page.set_viewport_size({"width":width,"height":800})
        assert page.locator('#v3-dashboard').evaluate('el=>el.scrollWidth<=el.clientWidth+1'),width
    with page.expect_download() as download:
        page.locator('#v3-export').click()
    import json
    export=json.loads(Path(download.value.path()).read_text())
    assert export['version']=='3.0' and 'hostname' not in export['device']
    assert not errors,errors
    browser.close()
print('PASS: mocked live metrics, bilingual switch, chart, mobile widths, redacted export')
