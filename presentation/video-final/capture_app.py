"""Capturi reale GetFit pentru prezentare; context temporar, profil fictiv Jason."""
from pathlib import Path
from datetime import datetime,timezone
import os,json,time,shutil,mimetypes
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
WEB=ROOT/'dist/device/web'
OUT=Path(os.environ.get('GETFIT_FILM_DIR','/workspace/artifacts/GetFit-film-2min'))/'captures'
OUT.mkdir(parents=True,exist_ok=True)
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH','/workspace/.getfit-build/playwright')
shots={}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,record_video_dir=str(OUT/'recording'),record_video_size={'width':390,'height':844})
 def route(r):
  path=unquote(urlparse(r.request.url).path).lstrip('/') or 'index.html';f=WEB/path
  if f.is_file():r.fulfill(path=str(f),content_type='text/javascript' if f.suffix in ('.mjs','.js') else mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  else:r.abort()
 ctx.route('**/*',route);ctx.add_init_script("localStorage.setItem('getfit-theme','dark')")
 page=ctx.new_page();page.clock.install(time=datetime(2026,11,2,12,tzinfo=timezone.utc));begin=time.monotonic()
 def shot(name,focus=None,element=None):
  if focus:page.locator(focus).first.scroll_into_view_if_needed()
  page.wait_for_timeout(650)
  if element:page.locator(element).first.screenshot(path=str(OUT/f'{name}.png'))
  else:page.screenshot(path=str(OUT/f'{name}.png'))
  shots[name]={'time':round(time.monotonic()-begin,3),'url':page.url,'scroll':page.evaluate('scrollY'),'element':element};print(name,flush=True)
 def wait_title(title):page.get_by_role('heading',name=title,exact=False).first.wait_for(timeout=40000)
 def hash_route(h):page.evaluate('(h)=>location.hash=h',h);page.wait_for_timeout(900)
 page.goto('https://appassets.androidplatform.net/index.html',wait_until='networkidle');page.locator('#startup-screen').wait_for(state='detached')
 shot('00-profiluri')
 page.locator('[data-action=new-profile]').click();page.locator('input[name=name]').fill('Jason');shot('01-profil-nume')
 page.locator('[name=pin]').fill('246810');page.locator('[name=repeat]').fill('246810');shot('02-profil-pin')
 page.get_by_role('button',name='Creează profilul →').click();wait_title('Construim rutina ta.')
 page.locator('select[name=goal]').select_option('general');page.locator('select[name=level]').select_option('2');page.locator('select[name=environment]').select_option('gym')
 shot('03-obiectiv',focus='[name=goal]')
 for gear in ['dumbbells','bench','barbell','rack','cable','machine']:page.locator(f'input[name=equipment][value={gear}]').check()
 page.locator('[name=frequency]').fill('3');page.locator('[name=minutes]').fill('45');shot('04-programare',focus='[name=frequency]')
 shot('05-echipament',focus='input[name=equipment]')
 button=page.get_by_role('button',name='Arată-mi cele 3 variante →');button.scroll_into_view_if_needed();shot('06-genereaza')
 button.click();wait_title('Alege varianta ta.')
 shot('07-variante')
 for i in range(3):
  page.locator('main .grid > article.card').nth(i).screenshot(path=str(OUT/f'07-varianta-{i+1}.png'))
 page.locator('main .grid > article.card').first.locator('summary').first.click();shot('08-varianta-detalii',focus='main .grid > article.card')
 page.locator('[data-action=choose]').first.click();wait_title('Programul meu.')
 shot('09-plan')
 # Acces de instrumentare numai pentru capturi: motorul și stocarea aplicației rămân cele reale.
 page.evaluate("""() => {window.filmWorker=new Worker('engine-worker.js',{type:'module'});let id=0;const pending=new Map();filmWorker.onmessage=e=>{const v=pending.get(e.data.id);if(v){pending.delete(e.data.id);e.data.ok?v.resolve(e.data.result):v.reject(Error(e.data.error))}};window.filmRPC=(action,payload={})=>new Promise((resolve,reject)=>{let key=++id;pending.set(key,{resolve,reject});filmWorker.postMessage({id:key,action,payload})})}""")
 data=page.evaluate("async()=>structuredClone((await import('./storage.mjs')).current().data)")
 (OUT/'profile-initial.json').write_text(json.dumps(data,indent=2))
 p=next(p for p in data['programs'] if p['id']==data['active_program']);firstday=p['weeks'][0]['plan']['days'][0];weekday=firstday['weekday']
 catalog=page.evaluate("()=>filmRPC('catalog')");byid={x['id']:x for x in catalog['exercises']}
 target=next((i['exercise_id'] for i in firstday['items'] if byid[i['exercise_id']]['equipment']),firstday['items'][0]['exercise_id'])
 (OUT/'catalog.json').write_text(json.dumps(catalog,indent=2))
 first_card=page.locator('main .grid.two > article.card').first
 first_card.locator('.exercise summary').first.click();shot('10-instructiuni',focus='main .grid.two > article.card .exercise')
 first_card.screenshot(path=str(OUT/'10-zi-plan.png'))
 hash_route(f'#workout/{p["id"]}/1/{weekday}');wait_title('Cum a fost antrenamentul?')
 shot('11-jurnal')
 sections=page.locator('.log-exercise');targetindex=None
 for i,item in enumerate(firstday['items']):
  difficulty=9 if item['exercise_id']==target else 7
  page.locator(f'[name=difficulty_{i}]').fill(str(difficulty))
  if item['exercise_id']==target:targetindex=i
  for si in range(item['sets']):
   loc=page.locator(f'[name=load_{i}_{si}]')
   if loc.is_enabled():loc.fill('20')
 shot('12-serii',focus=f'.log-exercise[data-index="{targetindex}"]')
 page.locator(f'.log-exercise[data-index="{targetindex}"]').screenshot(path=str(OUT/'12-exercitiu-jurnal.png'))
 shot('13-dificultate',focus=f'[name=difficulty_{targetindex}]')
 page.get_by_role('button',name='Salvează antrenamentul →').click();wait_title('Programul meu.');shot('14-salvat')
 # Încă două antrenamente fictive, fiecare validat de motor, în săptămâni distincte.
 page.clock.set_system_time(datetime(2026,11,25,12,tzinfo=timezone.utc))
 page.evaluate("""async ({target,weekday,weighted})=>{
 const store=await import('./storage.mjs');const d=structuredClone(store.current().data);const p=d.programs.find(x=>x.id===d.active_program);
 for (const week of [2,3]){
  const day=p.weeks[week-1].plan.days.find(d=>d.weekday===weekday);const start=new Date(p.starts_on+'T12:00:00');start.setDate(start.getDate()+(week-1)*7+((weekday-(start.getDay()+6)%7+7)%7));const on=start.toISOString().slice(0,10);
  const exercises=day.items.map(i=>({exercise_id:i.exercise_id,skipped:false,difficulty:i.exercise_id===target?9:7,notes:'',sets:Array.from({length:i.sets},()=>({repetitions:i.repetitions||null,duration_seconds:i.duration_seconds||null,load_kg:weighted.includes(i.exercise_id)?20:null}))}));
  const log=await filmRPC('log',{program:p,week,weekday,today:'2026-11-25',id:crypto.randomUUID(),data:{performed_on:on,duration_minutes:45,weight_kg:null,notes:'Exemplu de utilizare',exercises}});p.logs.push(log);
 }
 await store.save(d);
 }""",{'target':target,'weekday':weekday,'weighted':[id for id,ex in byid.items() if ex['equipment']]})
 hash_route('#plans');wait_title('Programul meu.');shot('15-dupa-antrenamente')
 page.locator('[data-action=recommend]').click();page.locator('[data-action=accept]').wait_for(timeout=40000)
 shot('16-recomandare',focus='section.notice')
 page.locator('section.notice').screenshot(path=str(OUT/'16-recomandare-card.png'))
 proposal=page.evaluate("async()=>{let d=(await import('./storage.mjs')).current().data;return d.programs.find(p=>p.id===d.active_program).proposal}")
 assert proposal and proposal['changes'];(OUT/'proposal.json').write_text(json.dumps(proposal,indent=2,ensure_ascii=False))
 page.locator('[data-action=accept]').click();page.locator('[data-action=accept]').wait_for(state='detached');shot('17-acceptat')
 page.locator(f'[data-action=week][data-week="{proposal["effective_week"]}"]').click();page.wait_for_timeout(1100);shot('18-plan-actualizat')
 page.locator('main .grid.two > article.card').first.screenshot(path=str(OUT/'18-zi-actualizata.png'))
 hash_route('#nutrition');wait_title('Mănâncă bine.');shot('19-alimentatie')
 page.locator('form[data-form=nutrition] [name=goal]').select_option('maintain')
 shot('20-preferinte-alimentare',focus='form[data-form=nutrition]')
 page.get_by_role('button',name='Propune 3 meniuri săptămânale →').click();page.locator('[data-action=choose-menu]').first.wait_for()
 shot('21-meniuri',focus='[data-action=choose-menu]')
 for i in range(3):page.locator('[data-action=choose-menu]').nth(i).locator('xpath=ancestor::div[contains(@class,"card")][1]').screenshot(path=str(OUT/f'21-meniu-{i+1}.png'))
 page.locator('[data-action=choose-menu]').first.click();page.locator('.meal-day').first.wait_for();shot('22-meniu-ales',focus='.meal-day')
 page.locator('.meal-day').first.screenshot(path=str(OUT/'22-meniu-zi.png'))
 page.locator('.meal-day [data-action=recipe]').first.click();page.locator('.recipe-detail').wait_for();shot('23-reteta')
 page.locator('.recipe-detail').screenshot(path=str(OUT/'23-reteta-completa.png'))
 page.get_by_role('heading',name='Ingrediente · 1 porție').scroll_into_view_if_needed();shot('24-ingrediente')
 page.get_by_role('heading',name='Preparare',exact=True).scroll_into_view_if_needed();shot('25-preparare')
 final=page.evaluate("async()=>structuredClone((await import('./storage.mjs')).current().data)")
 (OUT/'profile-final.json').write_text(json.dumps(final,indent=2,ensure_ascii=False))
 video=page.video.path();ctx.close();browser.close()
 (OUT/'shots.json').write_text(json.dumps({'recording':str(video),'shots':shots,'target_exercise':target,'weekday':weekday,'effective_week':proposal['effective_week']},indent=2,ensure_ascii=False))
 print('Capturi reale complete',flush=True)
