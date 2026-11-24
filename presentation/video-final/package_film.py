"""Pachet portabil cu montaj, capturi, surse scurtate și fonturi licențiate."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];ART=Path('/workspace/artifacts');PROJECT=ART/'GetFit-film-2min';DEST=Path('/workspace/.getfit-build/GetFit-montaj-editabil');DEST.mkdir(exist_ok=True)
for folder in ['assets','captures','intro','food','game','date-demonstrative']:(DEST/folder).mkdir(exist_ok=True)
data=json.loads((PROJECT/'edit.json').read_text());copied={};jobs=[]
def copy_asset(path):
 p=Path(path)
 if str(p) in copied:return copied[str(p)]
 if p.suffix=='.webm':rel=Path('assets/interfata-reala.webm')
 elif 'intro' in p.parts:rel=Path('intro')/p.name
 elif 'food' in p.parts:rel=Path('food')/p.name
 else:rel=Path('captures')/p.name
 shutil.copy2(p,DEST/rel);copied[str(p)]=str(rel);return str(rel)
for i,s in enumerate(data['shots']):
 if s.get('asset'):
  if s['mode']=='video' and '/attachments/' in s['asset']:
   rel=Path('game')/f'cadru-{i:02}.mp4';jobs.append((s['asset'],s['source_start'],s['source_duration'],DEST/rel));s['asset']=str(rel);s['source_start']=0
  else:s['asset']=copy_asset(s['asset'])
 if s.get('images'):s['images']=[copy_asset(p) for p in s['images']]
def trim(job):
 source,start,duration,out=job
 subprocess.run(['ffmpeg','-v','error','-ss',str(start),'-i',source,'-t',str(duration),'-vf','fps=60','-an','-c:v','libx264','-threads','1','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(out)],check=True)
with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(trim,jobs))
(DEST/'edit.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
for src,name in [(ROOT/'device/web/icon-512.png','icon-512.png'),(ART/'GetFit-video-test/wordmark.png','wordmark.png'),(Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),'DejaVuSans.ttf'),(Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),'DejaVuSans-Bold.ttf'),(Path('/usr/share/doc/fonts-dejavu-core/copyright'),'LICENTA_FONT.txt')]:shutil.copy2(src,DEST/'assets'/name)
for name in ['build_film.py','add_music.py']:shutil.copy2(ROOT/'presentation/video-final'/name,DEST/name)
for name in ['profile-initial.json','profile-final.json','proposal.json']:shutil.copy2(PROJECT/'captures'/name,DEST/'date-demonstrative'/name)
shutil.copy2(ROOT/'presentation/obsidian/GetFit-Video/GetFit - 10 Film complet.md',DEST/'Scenariu.md')
shutil.copy2(ROOT/'presentation/obsidian/GetFit-Video/GetFit - Texte 2 minute.srt',DEST/'GetFit-RO.srt')
(DEST/'README.md').write_text('''# GetFit — montaj editabil, 02:00

Filmul folosește cadrele utilizatorului, capturi reale GetFit și tranziția continuă aprobată. Format: 1920 × 1080, 60 fps, 120 secunde. Fără narator. Sunt incluse efectele sonore; **Poker Face nu este inclusă, fișierul muzical fiind încă în așteptare**.

## Reexportare

Python 3.12 sau ulterior, FFmpeg în PATH și bibliotecile de mai jos sunt suficiente; nu ai nevoie de server sau de aplicația GetFit pentru reexport.

```sh
python -m pip install numpy pillow opencv-python-headless
python build_film.py --project . --manifest edit.json
```

`edit.json` conține cele 38 de cadre, timpii, textele și căile relative. Textele pot fi schimbate acolo. Pentru o planșă de verificare înainte de export:

```sh
python build_film.py --project . --manifest edit.json --preview
```

## Muzica aleasă

După adăugarea fișierului muzical în acest folder:

```sh
python add_music.py --video GetFit-prezentare-2-minute.mp4 --music "Poker Face.mp3" --start 0 --out GetFit-cu-muzica.mp4
```

Muzica se normalizează și se amestecă cu efectele, fără reencodarea imaginii. Parametrul `--start` schimbă momentul de început al piesei.

## Fișiere

- `captures`: ecrane și elemente din interfața reală; nu sunt machete inventate.
- `assets/interfata-reala.webm`: înregistrarea efectivă a parcursului din aplicație, cu profil fictiv.
- `intro` și `food`: cele două tranziții video randate.
- `game`: numai fragmentele folosite în film; originalele utilizatorului rămân separate.
- `assets`: identitate și fonturi, cu licența inclusă.
- `date-demonstrative`: profilul fictiv Jason și recomandarea validată de motorul real. Cele trei înregistrări cu dificultate 9/10 duc la recomandarea 20 kg → 18 kg, din săptămâna 5, numai după acceptare.
- `Scenariu.md` și `GetFit-RO.srt`: scenariul și textele de lucru, în română.

Progresul, istoria ca secțiune separată, backup-ul, platformele, temele și blocul tehnic au fost eliminate din film conform cererii utilizatorului. Exportul final a fost verificat separat pentru durată și redare completă.
''')
archive=ART/'GetFit-montaj-editabil.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(DEST.rglob('*')):
  if p.is_file():z.write(p,Path(DEST.name)/p.relative_to(DEST))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('Pachet editabil:',archive,archive.stat().st_size,'bytes',flush=True)
