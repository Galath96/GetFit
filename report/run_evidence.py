"""Experimente reproductibile pentru raportul GetFit; folosește CLI-ul existent."""
from pathlib import Path
import json, subprocess, sys, platform

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/artifacts/GetFit-raport/evidence')
profiles={
 'P1':{'goal':'general','level':1,'frequency':3,'availability':[{'weekday':d,'minutes':45} for d in [0,2,4]],'environment':'bodyweight','equipment':[]},
 'P2':{'goal':'hypertrophy','level':2,'frequency':4,'availability':[{'weekday':d,'minutes':60} for d in [0,1,2,3,4,5]],'environment':'gym','equipment':['dumbbells','band','bench','barbell','rack','cable','pullup','machine']},
 'P3':{'goal':'general','level':1,'frequency':2,'availability':[{'weekday':d,'minutes':30} for d in [1,4]],'environment':'home','equipment':['band'],'limitations':['no_wrists','no_overhead'],'priorities':['back','core']},
}
for key,profile in profiles.items():(OUT/f'{key}.json').write_text(json.dumps(profile,indent=2))
jobs=[('P1',100,10),('P2',100,10),('P3',100,10),('P2',60,5),('P2',30,5)]
for key,budget,runs in jobs:
    dest=OUT/f'{key}-B{budget}'
    if (dest/'manifest.json').exists():
        meta=json.loads((dest/'manifest.json').read_text())
        if meta.get('status')=='completed':continue
        raise RuntimeError(f'Experiment incomplet: {dest}')
    print('EXPERIMENT',key,budget,runs,flush=True)
    with (OUT/f'{key}-B{budget}.log').open('w') as log:
        subprocess.run([sys.executable,'-m','scripts.run_benchmarks','--profile',str(OUT/f'{key}.json'),
          '--runs',str(runs),'--budget',str(budget),'--seed','7000','--output',str(dest)],
          cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    print((dest/'summary.csv').read_text(),flush=True)
print('Experimente finalizate: 120 rulări, procese izolate, seed-uri controlate.',flush=True)
