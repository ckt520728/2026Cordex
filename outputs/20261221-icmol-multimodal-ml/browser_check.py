"""啟動臨時 loopback server，驗收本機 Chrome。"""
import csv, json, io, threading, argparse
from pathlib import Path
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
import app

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',choices=['http://127.0.0.1:8765','http://127.0.0.1:8766'])
    parser.add_argument('--out',type=Path,default=Path('evidence/ms3d/browser'))
    args=parser.parse_args()
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    if not args.url:
        server=make_server('127.0.0.1',0,app.web)
        threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome',headless=True)
        page=b.new_page(viewport={'width':1440,'height':960})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        path=args.url or f'http://127.0.0.1:{server.server_port}'
        evidence=[]
        def download(key):
            with page.expect_download() as dl:
                page.locator(f'#downloads a[href$="{key}"]').first.click()
            return dl.value.path().read_bytes().decode('utf-8-sig')
        try:
            for code in app.CODES:
                page.goto(path)
                page.select_option('#case',code)
                if code=='V1':
                    bad=page.request.get(path+'/sample/V1').body().replace(b'subject_id',b'invalid_id')
                    page.set_input_files('#file',dict(name='bad.csv',mimeType='text/csv',buffer=bad))
                    page.wait_for_timeout(300)
                    page.screenshot(path=out/'invalid.png')
                if code=='MS3D':
                    page.goto(path+'/?case=MS3D')
                    assert page.input_value('#case')=='MS3D'
                    page.set_input_files('#file','validation/MS3D.csv')
                    page.locator('#preview:enabled').wait_for()
                    page.set_input_files('#omixis','validation/MS3D.tsv')
                else:
                    page.click('#load')
                page.click('#preview')
                page.wait_for_selector('#setup')
                if code=='V1':page.screenshot(path=out/'qc.png')
                page.click('#setup')
                page.click('#run')
                page.wait_for_selector('#downloads a',timeout=60000)
                manifest=json.loads(download('manifest.json'))
                assert manifest['case']==code
                report=download('report.html')
                assert manifest['run_id'] in report
                row={'case':code,'run_id':manifest['run_id']}
                if code=='MS3D':
                    assert '合成座標' in report and 'OMIXIS' in report
                    proteins=list(csv.DictReader(io.StringIO(download('proteins.csv'))))
                    residues=list(csv.DictReader(io.StringIO(download('residues.csv'))))
                    assert len(proteins)==2 and len(residues)==140
                    assert '79' in page.locator('#proteinInfo').inner_text()
                    view=page.locator('#backbone')
                    view.scroll_into_view_if_needed()
                    page.screenshot(path=out/'structure.png')
                    original=view.screenshot()
                    view.press('ArrowRight')
                    assert view.screenshot()!=original
                    page.click('#peptides')
                    assert page.locator('#peptides').is_checked()
                    page.select_option('#protein','DEMO2')
                    assert 'SIM2' in page.locator('#proteinInfo').inner_text()
                    offline=out/'MS3D.html'
                    offline.write_bytes(report.encode('utf8'))
                    page.context.set_offline(True)
                    page.goto(offline.resolve().as_uri())
                    page.wait_for_selector('#backbone')
                    assert 'SIM1' in page.locator('#proteinInfo').inner_text()
                    page.screenshot(path=out/'offline.png')
                    page.set_viewport_size({'width':390,'height':844})
                    assert page.evaluate('document.body.scrollWidth<=innerWidth')
                    page.click('#zoomIn')
                    page.click('#resetView')
                    page.select_option('#protein','DEMO2')
                    assert 'SIM2' in page.locator('#proteinInfo').inner_text()
                    page.screenshot(path=out/'mobile.png')
                    page.context.set_offline(False)
                    page.set_viewport_size({'width':1440,'height':960})
                    row.update(proteins=len(proteins),residues=len(residues),offline=True)
                elif code not in ('V2a','V2c'):
                    metrics=list(csv.DictReader(io.StringIO(download('metrics.csv'))))
                    table=page.locator('#metrics').inner_text()
                    key='MAE' if code=='V3' else 'AUPRC'
                    val=float(next(m[key] for m in metrics if m['model']=='early'))
                    assert any(f'{val:.{k}f}' in table for k in (3,4,5,6)),(val,table[:400])
                    row[key]=val
                page.screenshot(path=out/(code+'.png'),full_page=True)
                print(row,flush=True)
                evidence.append(row)
            assert not errors,errors
            (out/'checks.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
        except Exception:
            print(page.locator('body').inner_text()[:1100],errors)
            page.screenshot(path=out/'debug.png')
            raise
        finally:
            b.close()
            if not args.url:server.shutdown()
if __name__=='__main__':main()
