"""Înregistrare continuă a aplicației reale, fără decupaje de elemente UI.

Profil fictiv, context Chromium temporar; nu modifică profilurile utilizatorului.
"""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse, unquote
import json, mimetypes, shutil, time, os
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'dist/device/web'
OUT = Path('/workspace/artifacts/GetFit-film-fluid/capture')
OUT.mkdir(parents=True, exist_ok=True)
segments = {}
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', '/workspace/.getfit-build/playwright')

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'), headless=True,
                                 args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True,
                              record_video_dir=str(OUT/'recording'),
                              record_video_size={'width': 780, 'height': 1688})

    def route(r):
        f = WEB / (unquote(urlparse(r.request.url).path).lstrip('/') or 'index.html')
        if f.is_file():
            r.fulfill(path=str(f), content_type='text/javascript' if f.suffix in ('.js', '.mjs')
                      else mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
        else:
            r.abort()

    ctx.route('**/*', route)
    ctx.add_init_script("localStorage.setItem('getfit-theme','dark')")
    begin = time.monotonic()
    page = ctx.new_page()
    page.clock.install(time=datetime(2026, 11, 2, 12, tzinfo=timezone.utc))

    def wait(ms):
        page.wait_for_timeout(ms)

    def mark(name, end=False):
        key = 'end' if end else 'start'
        segments.setdefault(name, {})[key] = round(time.monotonic()-begin, 3)
        print(name, key, segments[name][key], flush=True)

    def glide(target=None, duration=1400, top=None, container=None):
        """Deplasare continuă cu viteză nulă la ambele capete, în viewport-ul real."""
        if target:
            loc = page.locator(target) if isinstance(target, str) else target
            target_y = loc.first.evaluate('(el)=>el.getBoundingClientRect().top+scrollY-145')
        else:
            target_y = top
        page.evaluate("""async ({y,ms,selector})=>{
          const node=selector?document.querySelector(selector):document.scrollingElement;
          const start=node.scrollTop;
          const end=Math.max(0,Math.min(y,node.scrollHeight-node.clientHeight));
          await new Promise(resolve=>{let began;function frame(now){began??=now;
            const p=Math.min(1,(now-began)/ms);const e=p*p*p*(p*(6*p-15)+10);
            node.scrollTop=start+(end-start)*e;
            if(p<1)requestAnimationFrame(frame);else resolve();}requestAnimationFrame(frame);});
        }""", {'y': target_y, 'ms': duration, 'selector': container})

    def pulse(loc):
        loc.evaluate("""el=>{const r=el.getBoundingClientRect();const p=document.createElement('i');
          p.style.cssText=`position:fixed;left:${r.left+r.width/2-16}px;top:${r.top+r.height/2-16}px;width:32px;height:32px;border:2px solid #A8DCE7;border-radius:50%;pointer-events:none;z-index:99999;background:#a8dce72b`;
          document.body.append(p);p.animate([{transform:'scale(.65)',opacity:0},{transform:'scale(1)',opacity:1,offset:.25},{transform:'scale(1.45)',opacity:0}],{duration:650,easing:'ease-out'}).onfinish=()=>p.remove();}""")

    def tap(target, scroll=True):
        loc = page.locator(target) if isinstance(target, str) else target
        loc = loc.first
        if scroll:
            box = loc.bounding_box()
            if box and (box['y'] < 90 or box['y']+box['height'] > 800):
                glide(loc, 1150)
        pulse(loc)
        loc.click(force=True)
        wait(450)

    def write(selector, value):
        loc = page.locator(selector).first
        pulse(loc)
        loc.fill('')
        loc.press_sequentially(value, delay=85)
        wait(180)

    def title(text):
        page.get_by_role('heading', name=text, exact=False).first.wait_for(timeout=60000)

    def rpc_setup():
        page.evaluate("""()=>{window.filmWorker=new Worker('engine-worker.js',{type:'module'});
          let id=0;const pending=new Map();filmWorker.onmessage=e=>{const p=pending.get(e.data.id);
          if(p){pending.delete(e.data.id);e.data.ok?p.resolve(e.data.result):p.reject(Error(e.data.error))}};
          window.filmRPC=(action,payload={})=>new Promise((resolve,reject)=>{const key=++id;
          pending.set(key,{resolve,reject});filmWorker.postMessage({id:key,action,payload})})}""")

    page.goto('https://appassets.androidplatform.net/index.html', wait_until='networkidle')
    page.locator('#startup-screen').wait_for(state='detached')
    wait(400)
    mark('profile')
    tap('[data-action=new-profile]')
    write('[name=name]', 'Jason')
    write('[name=pin]', '246810')
    write('[name=repeat]', '246810')
    wait(500)
    tap(page.get_by_role('button', name='Creează profilul →'))
    title('Construim rutina ta.')
    wait(700)
    mark('profile', True)

    mark('preferences')
    glide('[name=goal]', 1100)
    page.locator('[name=goal]').select_option('general')
    pulse(page.locator('[name=goal]'))
    wait(500)
    page.locator('[name=level]').select_option('2')
    glide('[name=environment]', 1100)
    page.locator('[name=environment]').select_option('gym')
    pulse(page.locator('[name=environment]'))
    wait(500)
    glide('[name=frequency]', 1350)
    wait(600)
    glide('input[name=equipment]', 1400)
    for gear in ['dumbbells', 'bench', 'barbell', 'rack', 'cable', 'machine']:
        loc = page.locator(f'input[name=equipment][value={gear}]')
        loc.check(force=True)
        wait(130)
    wait(700)
    glide(page.get_by_role('button', name='Arată-mi cele 3 variante →'), 1750)
    wait(550)
    tap(page.get_by_role('button', name='Arată-mi cele 3 variante →'))
    wait(350)
    mark('preferences', True)
    title('Alege varianta ta.')
    wait(800)

    mark('choices')
    glide('main .grid > article.card', 1300)
    wait(950)
    cards = page.locator('main .grid > article.card')
    glide(cards.nth(1), 1800)
    wait(950)
    glide(cards.nth(2), 1800)
    wait(950)
    glide(cards.nth(0), 2000)
    tap(cards.first.locator('summary').first)
    wait(950)
    glide(cards.first.locator('[data-action=choose]'), 1650)
    wait(500)
    tap('[data-action=choose]')
    title('Programul meu.')
    wait(700)
    mark('choices', True)

    rpc_setup()
    data = page.evaluate("async()=>structuredClone((await import('./storage.mjs')).current().data)")
    (OUT/'profile-initial.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
    program = next(p for p in data['programs'] if p['id'] == data['active_program'])
    firstday = program['weeks'][0]['plan']['days'][0]
    weekday = firstday['weekday']
    catalog = page.evaluate("()=>filmRPC('catalog')")
    byid = {e['id']: e for e in catalog['exercises']}
    target = next((i['exercise_id'] for i in firstday['items'] if i['exercise_id']=='barbell_press'),
                  next(i['exercise_id'] for i in firstday['items'] if byid[i['exercise_id']]['equipment']))
    index = next(i for i,item in enumerate(firstday['items']) if item['exercise_id']==target)
    print('TARGET', target, index, flush=True)
    firstcard = page.locator('main .grid.two > article.card').first

    mark('plan')
    glide('.week-tabs', 1200)
    wait(1400)
    glide(firstcard, 1200)
    wait(1700)
    mark('plan', True)

    mark('instructions')
    exercise = firstcard.locator('.exercise').nth(index)
    glide(exercise, 1400)
    tap(exercise.locator('summary'))
    wait(2500)
    glide(top=page.evaluate('scrollY')+160, duration=1250)
    wait(900)
    mark('instructions', True)

    # Navigarea și formularul sunt cele reale. Marcăm separat deplasarea până la buton.
    glide(firstcard.locator('a[href^="#workout/"]'), 2100)
    mark('journal')
    tap(firstcard.locator('a[href^="#workout/"]'))
    title('Cum a fost antrenamentul?')
    wait(650)
    glide(f'.log-exercise[data-index="{index}"]', 1600)
    for i,item in enumerate(firstday['items']):
        if i != index:
            page.locator(f'[name=difficulty_{i}]').evaluate("el=>{el.value='7';el.dispatchEvent(new Event('input',{bubbles:true}))}")
            for si in range(item['sets']):
                load = page.locator(f'[name=load_{i}_{si}]')
                if load.is_enabled():
                    # Completăm celelalte exerciții în afara cadrului; nu inventăm rezultate reale.
                    load.evaluate("el=>{el.value='20';el.dispatchEvent(new Event('input',{bubbles:true}))}")
    for si in range(firstday['items'][index]['sets']):
        write(f'[name=load_{index}_{si}]', '20')
        wait(400)
    glide(f'[name=difficulty_{index}]', 1200)
    write(f'[name=difficulty_{index}]', '9')
    wait(1000)
    mark('journal', True)
    glide(page.get_by_role('button', name='Salvează antrenamentul →'), 2200)
    mark('save')
    tap(page.get_by_role('button', name='Salvează antrenamentul →'))
    title('Programul meu.')
    wait(1300)
    mark('save', True)

    # Două alte loguri fictive, validate de motorul real, pentru a demonstra adaptarea.
    page.clock.set_system_time(datetime(2026, 11, 25, 12, tzinfo=timezone.utc))
    page.evaluate("""async ({target,weekday,weighted})=>{
      const s=await import('./storage.mjs');const d=structuredClone(s.current().data);
      const p=d.programs.find(p=>p.id===d.active_program);
      for(const week of [2,3]){const day=p.weeks[week-1].plan.days.find(d=>d.weekday===weekday);
        const start=new Date(p.starts_on+'T12:00:00');start.setDate(start.getDate()+(week-1)*7+((weekday-(start.getDay()+6)%7+7)%7));
        const exercises=day.items.map(i=>({exercise_id:i.exercise_id,skipped:false,
          difficulty:i.exercise_id===target?9:7,notes:'',sets:Array.from({length:i.sets},()=>({
          repetitions:i.repetitions||null,duration_seconds:i.duration_seconds||null,
          load_kg:weighted.includes(i.exercise_id)?20:null}))}));
        const log=await filmRPC('log',{program:p,week,weekday,today:'2026-11-25',id:crypto.randomUUID(),
          data:{performed_on:start.toISOString().slice(0,10),duration_minutes:45,weight_kg:null,
          notes:'Exemplu de utilizare',exercises}});p.logs.push(log);
      }await s.save(d);
    }""", {'target': target, 'weekday': weekday, 'weighted': [k for k,e in byid.items() if e['equipment']]})
    page.reload(wait_until='networkidle')
    page.locator('#startup-screen').wait_for(state='detached')
    # Reîncărcarea blochează profilul local; îl redeschidem fără a filma acest pasaj.
    if page.locator('[data-action=unlock]').count():
        tap('[data-action=unlock]')
        page.locator('[name=pin]').fill('246810')
        tap(page.get_by_role('button',name='Deschide profilul →'))
    page.evaluate("location.hash='#plans'")
    title('Programul meu.')
    rpc_setup()
    glide('[data-action=recommend]', 2300)
    wait(600)
    mark('recommendation')
    tap('[data-action=recommend]')
    page.locator('[data-action=accept]').wait_for(timeout=60000)
    wait(550)
    glide('section.notice', 1500)
    wait(3200)
    glide('[data-action=accept]', 1300)
    wait(2200)
    proposal = page.evaluate("async()=>{const d=(await import('./storage.mjs')).current().data;return d.programs.find(p=>p.id===d.active_program).proposal}")
    assert proposal and proposal['changes']
    (OUT/'proposal.json').write_text(json.dumps(proposal, ensure_ascii=False, indent=2))
    tap('[data-action=accept]')
    page.locator('[data-action=accept]').wait_for(state='detached')
    wait(1100)
    mark('recommendation', True)

    mark('updated')
    glide('.week-tabs', 1000)
    tap(f'[data-action=week][data-week="{proposal["effective_week"]}"]')
    wait(650)
    firstcard = page.locator('main .grid.two > article.card').first
    glide(firstcard.locator('.exercise').nth(index), 1500)
    wait(2200)
    mark('updated', True)

    # Tranziția jocului deschide direct ecranul Alimentație; filmăm parcursul de acolo.
    page.evaluate("location.hash='#nutrition'")
    title('Mănâncă bine.')
    wait(800)
    mark('nutrition')
    glide('form[data-form=nutrition]', 1250)
    pulse(page.locator('form[data-form=nutrition] [name=goal]'))
    page.locator('form[data-form=nutrition] [name=goal]').select_option('maintain')
    wait(600)
    glide(page.get_by_role('button', name='Propune 3 meniuri săptămânale →'), 1400)
    tap(page.get_by_role('button', name='Propune 3 meniuri săptămânale →'))
    page.locator('[data-action=choose-menu]').first.wait_for()
    glide('[data-action=choose-menu]', 1000)
    wait(650)
    tap('[data-action=choose-menu]')
    page.locator('.meal-day').first.wait_for()
    glide('.meal-day', 1450)
    wait(1100)
    tap('.meal-day [data-action=recipe]')
    page.locator('.recipe-detail').wait_for()
    page.locator('#dialog').evaluate('el=>el.scrollTop=0')
    wait(1800)
    wait(500)
    page.evaluate("""async()=>{const el=document.querySelector('#dialog');const max=el.scrollHeight-el.clientHeight;
      await new Promise(resolve=>{let start;function f(t){start??=t;const p=Math.min(1,(t-start)/3300);
        el.scrollTop=max*p*p*(3-2*p);if(p<1)requestAnimationFrame(f);else resolve()}requestAnimationFrame(f)})}""")
    wait(2000)
    mark('nutrition', True)
    final = page.evaluate("async()=>structuredClone((await import('./storage.mjs')).current().data)")
    (OUT/'profile-final.json').write_text(json.dumps(final, ensure_ascii=False, indent=2))
    assert next(p for p in final['programs'] if p['id']==final['active_program'])['version']==2
    video = page.video.path()
    ctx.close()
    browser.close()
    (OUT/'segments.json').write_text(json.dumps({'recording':str(video),'segments':segments,
        'target':target,'exercise':byid[target]['name'],'effective_week':proposal['effective_week']},ensure_ascii=False,indent=2))
    print('Înregistrare continuă completă:', video, flush=True)
