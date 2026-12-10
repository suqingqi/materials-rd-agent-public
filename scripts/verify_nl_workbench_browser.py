"""Optional browser smoke test, with simulated DeepSeek responses; no external API call.
Run from project root: python -m scripts.verify_nl_workbench_browser
Requires Playwright and Chromium (CHROMIUM_PATH optional).
"""
import json,os,threading
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from rd_agent.workbench import Workspace,make_server
from rd_agent.parameter_extractor import EXAMPLE,FIELDS,clauses,inspect_request

def simulate(text):
    p=dict(zip(FIELDS,clauses(EXAMPLE)))
    if '基底为N-BK7' not in text:p['substrate']=None
    return inspect_request(text,p)

def main():
    with patch.dict(os.environ,{'DEEPSEEK_API_KEY':'test-only'}),patch('rd_agent.workbench.deepseek_extract',side_effect=simulate) as extract:
        ws=Workspace();server=make_server(ws,0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True,args=['--no-sandbox']);page=browser.new_page(accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}');page.locator('#caseList button').first.wait_for();assert page.locator('#nlBtn').is_disabled();assert extract.call_count==0
                page.locator('#nlConsent').check();page.locator('#nlBtn').click();page.locator('#planBox').wait_for(state='visible');assert page.locator('#runBtn').is_disabled();assert '参数校验通过' in page.locator('#nlDetails').inner_text();assert len(ws.history)==0
                page.locator('#approve').check();page.locator('#runBtn').click();page.locator('#resultBox').wait_for(state='visible');assert '94 nm' in page.locator('#summary').inner_text();assert '18' in page.locator('#summary').inner_text()
                with page.expect_download() as event:page.locator('#exportJson').click()
                data=json.loads(Path(event.value.path()).read_text());assert data['parameter_extraction']['status']=='READY_FOR_REVIEW'
                page.locator('#nlRequest').fill(EXAMPLE.replace('基底为N-BK7；',''));assert page.locator('#planBox').is_hidden();assert page.locator('#runBtn').is_disabled();page.locator('#nlConsent').check();page.locator('#nlBtn').click();page.locator('#nlOutput').wait_for(state='visible');assert '缺失：基底材料' in page.locator('#nlDetails').inner_text();assert page.locator('#planBox').is_hidden();assert len(ws.history)==1
                page.locator('[data-key="forward"]').click();page.locator('#planBtn').click();page.locator('#planBox').wait_for(state='visible');page.locator('#approve').check();page.locator('#runBtn').click();page.locator('#resultBox').wait_for(state='visible');assert page.locator('#outcome').inner_text()=='执行完成';assert not errors,errors;browser.close()
            assert extract.call_count==2
            print('PASS: consent, extraction, approval, 94 nm, export, missing-parameter block, original offline workflow; mocked API')
        finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':main()
