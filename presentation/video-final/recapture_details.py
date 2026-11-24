"""Detalii reale fără notificări suprapuse; profilul demonstrativ este izolat."""
from pathlib import Path
from datetime import datetime,timezone
import json,shutil,mimetypes,time
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=Path('/workspace/artifacts/GetFit-film-2min/captures');WEB=ROOT/'dist/device/web'
d=json.loads((OUT/'profile-final.json').read_text());p=next(p for p in d['programs'] if p['id']==d['active_program']);old=p['history'][-1];p['version']=old['version'];p['weeks']=old['weeks'];p['history']=[];p['proposal']=json.loads((OUT/'proposal.json').read_text())
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox']);c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
 def route(r):
  f=WEB/(unquote(urlparse(r.request.url).path).lstrip('/') or 'index.html')
  if f.is_file():r.fulfill(path=str(f),content_type='text/javascript' if f.suffix in ('.js','.mjs') else mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  else:r.abort()
 c.route('**/*',route);c.add_init_script("localStorage.setItem('getfit-theme','dark')");page=c.new_page();page.clock.install(time=datetime(2026,11,25,12,tzinfo=timezone.utc));page.goto('https://appassets.androidplatform.net/index.html');page.locator('#startup-screen').wait_for(state='detached')
 page.evaluate("async d=>{const s=await import('./storage.mjs');await s.createProfile('Jason','246810',d);location.hash='#plans'}",d)
 page.locator('[data-action=accept]').wait_for(timeout=40000)
 page.locator('section.notice').scroll_into_view_if_needed();page.wait_for_timeout(800);page.screenshot(path=str(OUT/'16-recomandare.png'));page.locator('section.notice').screenshot(path=str(OUT/'16-recomandare-card.png'))
 page.locator('[data-action=accept]').click();page.locator('[data-action=accept]').wait_for(state='detached');page.wait_for_timeout(6600)
 effective=d['programs'][0]['proposal']['effective_week'];page.locator(f'[data-action=week][data-week="{effective}"]').click();page.wait_for_timeout(900)
 page.screenshot(path=str(OUT/'18-plan-actualizat.png'));page.locator('main .grid.two > article.card').first.screenshot(path=str(OUT/'18-zi-actualizata.png'))
 page.evaluate("location.hash='#nutrition'");page.get_by_role('heading',name='Mănâncă bine.',exact=False).wait_for();page.wait_for_timeout(700);page.screenshot(path=str(OUT/'19-alimentatie.png'))
 page.locator('form[data-form=nutrition]').scroll_into_view_if_needed();page.wait_for_timeout(600);page.screenshot(path=str(OUT/'20-preferinte-alimentare.png'))
 page.locator('.meal-day').first.scroll_into_view_if_needed();page.wait_for_timeout(600);page.screenshot(path=str(OUT/'22-meniu-ales.png'));page.locator('.meal-day').first.screenshot(path=str(OUT/'22-meniu-zi.png'))
 page.locator('.meal-day [data-action=recipe]').first.click();page.locator('.recipe-detail').wait_for();page.locator('#dialog').evaluate('(el)=>el.scrollTop=0');page.wait_for_timeout(900)
 page.screenshot(path=str(OUT/'23-reteta.png'));page.locator('#dialog').screenshot(path=str(OUT/'23-reteta-card.png'))
 page.locator('#dialog').evaluate("el=>{const h=[...el.querySelectorAll('h3')].find(x=>x.textContent.includes('Ingrediente'));el.scrollTop+=h.getBoundingClientRect().top-el.getBoundingClientRect().top-25}");page.wait_for_timeout(600);page.screenshot(path=str(OUT/'24-ingrediente.png'))
 page.locator('#dialog').evaluate("el=>el.scrollTop=el.scrollHeight");page.wait_for_timeout(600);page.screenshot(path=str(OUT/'25-preparare.png'))
 c.close();b.close();print('Detalii recapturate: recomandare, plan viitor, meniu și rețetă')
