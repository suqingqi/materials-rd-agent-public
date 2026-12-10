import json,os,threading,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from rd_agent.workbench import Workspace,make_server
from rd_agent.storage import Store
from rd_agent.adapters import import_case,import_predictions
root=os.environ['COPILOT_ROOT']
with tempfile.TemporaryDirectory() as tmp:
 db=Path(tmp)/'test.sqlite3';Store(db).import_samples(import_case(root)+import_predictions(root),'actual Copilot')
 ws=Workspace(db);server=make_server(ws,0);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
 results=[]; errors=[]
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True);page=browser.new_page(viewport={'width':1360,'height':1000},accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(f'http://127.0.0.1:{server.server_port}');page.locator('#caseList button').first.wait_for()
   for key,outcome in [('evidence','执行完成'),('readiness','证据不足'),('forward','执行完成'),('inverse','执行完成'),('infeasible','无可行设计'),('benchmark','证据不足'),('replay','证据不足')]:
    page.locator(f'[data-key="{key}"]').click();page.locator('#planBtn').click();page.locator('#planBox').wait_for(state='visible');assert page.locator('#runBtn').is_disabled();page.locator('#approve').check();page.locator('#runBtn').click();page.locator('#resultBox').wait_for(state='visible');assert page.locator('#outcome').inner_text()==outcome
    # Verify actual displayed content and visible warnings
    summary=page.locator('#summary').inner_text();assert page.locator('#warnings').is_visible();assert '适用边界' in page.locator('#warnings').inner_text()
    if key=='evidence':assert '37.8' in summary and 'EVA5' in summary
    if key=='inverse':
     assert '94 nm' in summary and '32' in summary;assert page.locator('#chart').is_visible()
     page.screenshot(path='workbench_browser_preview.png',full_page=True)
     with page.expect_download() as info: page.locator('#exportJson').click()
     dl=info.value; export=json.loads(Path(dl.path()).read_text());assert export['result']['outcome']=='COMPLETED'
     with page.expect_download() as info:page.locator('#exportMd').click()
     assert '适用边界' in Path(info.value.path()).read_text()
    results.append({'case':key,'outcome':outcome,'summary':summary[:450]})
   # Parameter modification invalidates previous approval
   page.locator('[data-key="forward"]').click();page.locator('#planBtn').click();page.locator('#approve').check();page.locator('#thickness').fill('120');page.locator('#request').click();assert page.locator('#planBox').is_hidden();page.locator('#planBtn').click();assert '120' in page.locator('#planText').inner_text();assert page.locator('#runBtn').is_disabled()
   # History reload after seven cases
   page.wait_for_function("document.querySelectorAll('#history button').length === 7");assert page.locator('#history button').count()==7;page.locator('#history button').last.click();assert 'EVA5' in page.locator('#summary').inner_text();assert not errors,errors
   browser.close()
 finally:server.shutdown();server.server_close();t.join()
 print(json.dumps({'browser':'Chromium headless via Playwright','case_results':results,'downloads':'JSON and Markdown validated','edited_parameter_requires_reapproval':True,'history_reload':True,'page_errors':errors},ensure_ascii=False,indent=2))
