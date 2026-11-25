"""Tabele, grafice și scheme ale raportului, din fișierele experimentale reale."""
from pathlib import Path
import os,json,platform,statistics,hashlib,sys
from collections import Counter
from datetime import datetime
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/artifacts/GetFit-raport')
E=OUT/'evidence';A=OUT/'assets';A.mkdir(exist_ok=True)
os.environ['MPLCONFIGDIR']=str(OUT/'mpl-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch

plt.rcParams.update({'font.family':'Liberation Serif','font.size':11,'axes.spines.top':False,
 'axes.spines.right':False,'figure.facecolor':'white','axes.facecolor':'white',
 'savefig.facecolor':'white','axes.labelsize':11,'legend.fontsize':10})
COLORS={'SA':'#5545b6','TS':'#00767c','ACO':'#9c5400'}
NAMES=['SA','TS','ACO']

def load(profile,budget):
    folder=E/f'{profile}-B{budget}'
    meta=json.loads((folder/'manifest.json').read_text())
    assert meta['status']=='completed',folder
    return [json.loads(s) for s in (folder/'runs.jsonl').read_text().splitlines()],meta

def statistics_for(rows):
    scores=[r['best_score'] for r in rows if r['best_score'] is not None and r['objective_evaluations']==r['configuration']['evaluation_budget']]
    assert scores and len(scores)==len(rows)
    return {'n':len(rows),'valid':sum(r['best_plan'] is not None for r in rows),
      'min':min(scores),'mean':statistics.mean(scores),'max':max(scores),
      'median':statistics.median(scores),'std':statistics.stdev(scores),
      'seconds':statistics.mean(r['execution_time'] for r in rows),
      'memory_kib':statistics.mean(r['peak_memory']/1024 for r in rows),'scores':scores}

def save(fig,name):
    fig.tight_layout(pad=1.1)
    fig.savefig(A/(name+'.png'),dpi=210)
    plt.close(fig)

def box(ax,x,y,w,h,text):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.006,rounding_size=0.02',
       linewidth=1,edgecolor='#263442',facecolor='#e4f2f5'))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=10.4)

def arrow(ax,a,b,text='',both=False):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='<->' if both else '-|>',mutation_scale=12,color='#263442',linewidth=1))
    if text:ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.018,text,ha='center',va='bottom',fontsize=9)

def diagrams():
    fig,ax=plt.subplots(figsize=(7.0,2.0));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    labels=['Profil și\nrestricții','3 variante\ncompatibile','Program\nales','Jurnalul\nsesiunilor','Recomandare\nși acceptare']
    for i,s in enumerate(labels):box(ax,.01+i*.2,.35,.17,.46,s)
    for i in range(4):arrow(ax,(.18+i*.2,.58),(.21+i*.2,.58))
    arrow(ax,(.9,.32),(.9,.13));arrow(ax,(.9,.13),(.49,.13),'modificări pentru viitor');arrow(ax,(.49,.13),(.49,.33))
    save(fig,'user-flow')

    fig,ax=plt.subplots(figsize=(7.0,3.1));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    box(ax,.02,.68,.32,.23,'Interfață comună\nHTML · CSS · JavaScript')
    box(ax,.02,.10,.32,.26,'IndexedDB / profiles\nmetadate + conținut criptat')
    box(ax,.54,.68,.43,.23,'Web Worker → Pyodide\nmesaje JSON, identificator de cerere')
    box(ax,.54,.11,.43,.29,'Motor Python\nmodele · catalog · validare\nSA / TS / ACO · recomandări')
    arrow(ax,(.35,.80),(.53,.80),'cereri / răspunsuri',both=True)
    arrow(ax,(.18,.67),(.18,.38),'salvare / citire',both=True)
    arrow(ax,(.76,.67),(.76,.42),'handle / dispatch',both=True)
    ax.set_ylim(0,1.16)
    ax.text(.5,1.06,'Windows: Electron       Android: WebView\nActive locale; fără server HTTP GetFit',ha='center',fontsize=10.5)
    save(fig,'architecture')

    fig,ax=plt.subplots(figsize=(7.0,3.5));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    box(ax,.02,.55,.40,.39,'Înregistrare persistentă\nid, name, updated, revision\nsalt, rounds, iv, ciphertext\nfailures, blockedUntil')
    box(ax,.57,.55,.40,.39,'Document decriptat în sesiune\nprofile, programs, active_program\nnutrition, menu, archivedMenus')
    arrow(ax,(.43,.75),(.56,.75),'PIN → cheie')
    box(ax,.02,.04,.27,.30,'Program\n8 weeks, logs, reviews\nhistory, proposal, version')
    box(ax,.36,.04,.27,.30,'Săptămână / zi\nplan, loads\nitems, warmup')
    box(ax,.70,.04,.27,.30,'Înregistrare\nversion, snapshot\ndata, week, weekday')
    arrow(ax,(.77,.53),(.15,.36));arrow(ax,(.29,.19),(.35,.19));arrow(ax,(.65,.19),(.69,.19))
    save(fig,'data-model')

    fig,ax=plt.subplots(figsize=(7.0,2.7));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    box(ax,.01,.58,.24,.30,'Profil validat\nalegerea zilelor comune')
    box(ax,.38,.58,.24,.30,'SA · TS · ACO\n60 evaluări fiecare')
    box(ax,.75,.58,.24,.30,'Semnături distincte\nconstrucție suplimentară')
    arrow(ax,(.26,.73),(.37,.73));arrow(ax,(.63,.73),(.74,.73))
    box(ax,.75,.07,.24,.27,'Validare finală\n3 variante sau explicație')
    box(ax,.38,.07,.24,.27,'Alegerea utilizatorului\ncrearea celor 8 săptămâni')
    box(ax,.01,.07,.24,.27,'Jurnal și versiuni\npersistență criptată')
    arrow(ax,(.87,.57),(.87,.35));arrow(ax,(.74,.20),(.63,.20));arrow(ax,(.37,.20),(.26,.20))
    save(fig,'generation')

    fig,ax=plt.subplots(figsize=(7.0,3.0));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    box(ax,.01,.63,.28,.28,'Minimum 3 jurnale\nobservații repetate pe exercițiu')
    box(ax,.37,.63,.28,.28,'Analiză dificultate / completare\nregulă și motiv explicat')
    box(ax,.73,.63,.26,.28,'Propunere pentru viitor\nversiune și amprente')
    arrow(ax,(.3,.77),(.36,.77));arrow(ax,(.66,.77),(.72,.77))
    box(ax,.73,.10,.26,.29,'Utilizatorul acceptă\nse reverifică datele')
    box(ax,.37,.10,.28,.29,'Versiune nouă\nse păstrează istoricul')
    box(ax,.01,.10,.28,.29,'Refuz / date schimbate\nprogramul nu se modifică')
    arrow(ax,(.86,.61),(.86,.41));arrow(ax,(.72,.24),(.66,.24),'valid')
    arrow(ax,(.86,.09),(.86,.025))
    arrow(ax,(.86,.025),(.15,.025),'refuz / date schimbate')
    arrow(ax,(.15,.025),(.15,.09))
    save(fig,'adaptation')

def screenshots():
    src=Path('/workspace/artifacts/GetFit-film-2min/captures')
    font=ImageFont.truetype(str(next(Path('/usr/share/fonts').rglob('LiberationSerif-Regular.ttf'))),29)
    pairs={'screens-program':('07-variante','09-plan','a) Alegerea variantei','b) Programul de 8 săptămâni'),
      'screens-adaptation':('12-serii','16-recomandare','a) Înregistrarea seriilor','b) Recomandarea și motivul'),
      'screens-nutrition':('22-meniu-ales','23-reteta','a) Meniul ales','b) Deschiderea rețetei')}
    for name,(left,right,la,lb) in pairs.items():
        out=Image.new('RGB',(1740,1760),'white');d=ImageDraw.Draw(out)
        for x,n,label in [(40,left,la),(920,right,lb)]:
            im=Image.open(src/(n+'.png')).convert('RGB');im.thumbnail((780,1688))
            out.paste(im,(x,65));d.rectangle((x-1,64,x+im.width,65+im.height),outline='#272B3B',width=2)
            d.text((x+8,13),label,font=font,fill='black')
        out.save(A/(name+'.png'),optimize=True)

def main():
    data={'profiles':{},'summary':{},'rows':{}}
    all_count=0
    for profile in ['P1','P2','P3']:
        rows,meta=load(profile,100);all_count+=len(rows)
        data['profiles'][profile]=meta['profile'];data['rows'][profile]=rows
        data['summary'][profile]={n:statistics_for([r for r in rows if r['algorithm_name']==n]) for n in NAMES}
        fig,ax=plt.subplots(figsize=(7.0,3.5))
        scores=[]
        for i,n in enumerate(NAMES):
            stats=data['summary'][profile][n];scores+=stats['scores']
            jitter=np.linspace(-.13,.13,stats['n'])
            ax.scatter(i+jitter,stats['scores'],s=19,color=COLORS[n],alpha=.65,label='Rulări individuale' if i==0 else None)
            ax.errorbar(i,stats['mean'],yerr=[[stats['mean']-stats['min']],[stats['max']-stats['mean']]],fmt='D',markersize=6,color='black',capsize=7,lw=1.4,label='Media și intervalul min–max' if i==0 else None)
        ax.set_xticks(range(3),NAMES);ax.set(ylabel='Scor valid',ylim=(min(scores)-1,max(scores)+1))
        ax.grid(axis='y',alpha=.2);ax.legend(loc='best',frameon=False)
        save(fig,'quality-'+profile)
    p2=data['rows']['P2']
    histories={n:np.array([[p['best_score'] for p in r['convergence_history']] for r in p2 if r['algorithm_name']==n],float) for n in NAMES}
    data['convergence']={n:np.nanmedian(v,axis=0).tolist() for n,v in histories.items()}
    fig,ax=plt.subplots(figsize=(7.0,3.5))
    for n in NAMES:ax.plot(range(1,101),data['convergence'][n],color=COLORS[n],label=n,lw=1.6)
    ax.set(xlabel='Evaluări ale funcției obiectiv',ylabel='Mediana celui mai bun scor valid');ax.legend(frameon=False);ax.grid(alpha=.2)
    save(fig,'convergence')
    sensitivity={}
    for budget in [30,60,100]:
        if budget==100:rows=[r for r in p2 if r['seed']<7005]
        else:
            rows,_=load('P2',budget);all_count+=len(rows)
        sensitivity[str(budget)]={n:statistics_for([r for r in rows if r['algorithm_name']==n]) for n in NAMES}
    data['sensitivity']=sensitivity;data['run_count']=all_count
    fig,ax=plt.subplots(figsize=(7.0,3.5))
    for n in NAMES:
        values=[sensitivity[str(b)][n] for b in [30,60,100]]
        m=np.array([v['mean'] for v in values]);lo=np.array([v['min'] for v in values]);hi=np.array([v['max'] for v in values])
        ax.errorbar([30,60,100],m,yerr=[m-lo,hi-m],fmt='o-',capsize=4,color=COLORS[n],label=n,lw=1.4)
    ax.set(xlabel='Bugetul de evaluări',ylabel='Media scorului valid');ax.set_xticks([30,60,100]);ax.legend(frameon=False);ax.grid(alpha=.2)
    save(fig,'sensitivity')
    fig,axes=plt.subplots(1,2,figsize=(7.0,3.5))
    for ax,metric,label in [(axes[0],'execution_time','Timp instrumentat, s (scară log)'),(axes[1],'peak_memory','Vârf alocări Python, KiB')]:
        for i,n in enumerate(NAMES):
            vals=[r[metric]/(1024 if metric=='peak_memory' else 1) for r in p2 if r['algorithm_name']==n]
            ax.bar(i,statistics.mean(vals),color=COLORS[n],alpha=.72)
            ax.scatter(i+np.linspace(-.12,.12,len(vals)),vals,s=10,color='black',zorder=3)
        ax.set_xticks(range(3),NAMES);ax.set_ylabel(label);ax.grid(axis='y',alpha=.2)
    axes[0].set_yscale('log');save(fig,'resources')
    data['environment']={k:meta[k] for k in ['python','platform','dependencies','measurement','code_head']}
    data['environment']['cpu']=next((s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')),'nespecificat')
    for n in ['cpu.max','memory.max']:
        p=Path('/sys/fs/cgroup')/n
        if p.exists():data['environment'][n]=p.read_text().strip()
    data['tests']=json.loads((E/'test-counts.json').read_text())
    data['word_counts']={}
    (OUT/'report-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    diagrams();screenshots()
    print('Active și date:',OUT,'rulări:',all_count,flush=True)

if __name__=='__main__':main()
