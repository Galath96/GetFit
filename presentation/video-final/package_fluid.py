"""Surse portabile ale reviziei fluide: numai video pentru interfața aplicației."""
from pathlib import Path
import json, shutil, subprocess, zipfile

ROOT=Path(__file__).resolve().parents[2]
ART=Path('/workspace/artifacts')
PROJECT=ART/'GetFit-film-fluid'
DEST=Path('/workspace/.getfit-build/GetFit-montaj-fluid-editabil')
DEST.mkdir(exist_ok=True)
for name in ['assets','interface','intro','food','game','date-demonstrative']:
    (DEST/name).mkdir(exist_ok=True)
data=json.loads((PROJECT/'edit-fluid.json').read_text())
music=data.get('music',{})
if music.get('asset'):
    source=Path(music['asset'])
    if not source.is_absolute():source=PROJECT/source
    relative=Path('assets/TouchMe-KREAM.mp3')
    shutil.copy2(source,DEST/relative)
    music['asset']=str(relative)
for index,s in enumerate(data['shots']):
    if not s.get('asset'):
        continue
    p=Path(s['asset'])
    if '/attachments/' in str(p):
        rel=Path('game')/f'cadru-{index:02}.mp4'
        subprocess.run(['ffmpeg','-v','error','-ss',str(s['source_start']),'-i',str(p),
           '-t',str(s['source_duration']),'-vf','fps=60','-an','-c:v','libx264','-threads','2',
           '-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',
           '-y',str(DEST/rel)],check=True)
        s['source_start']=0
    else:
        folder='interface' if s['mode']=='motion' else 'intro' if 'intro' in p.parts else 'food'
        rel=Path(folder)/p.name
        shutil.copy2(p,DEST/rel)
    s['asset']=str(rel)
(DEST/'edit-fluid.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
for path,name in [(ROOT/'device/web/icon-512.png','icon-512.png'),
                  (ART/'GetFit-video-test/wordmark.png','wordmark.png'),
                  (Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),'DejaVuSans.ttf'),
                  (Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),'DejaVuSans-Bold.ttf'),
                  (Path('/usr/share/doc/fonts-dejavu-core/copyright'),'LICENTA_FONT.txt'),
                  (PROJECT/'assets/GetFit-efecte.wav','GetFit-efecte.wav')]:
    shutil.copy2(path,DEST/'assets'/name)
for name in ['build_fluid.py','build_film.py','add_music.py']:
    shutil.copy2(ROOT/'presentation/video-final'/name,DEST/name)
for name in ['profile-initial.json','profile-final.json','proposal.json','segments.json']:
    shutil.copy2(PROJECT/'capture'/name,DEST/'date-demonstrative'/name)
(DEST/'README.md').write_text('''# GetFit — prezentare fluidă, 02:00

Revizie realizată după cererea de eliminare a capturilor statice și a cardurilor decupate. Toate secvențele aplicației sunt înregistrări ale viewport-ului întreg: apăsări, derulare și navigare reale. Interfața nu este recompusă din elemente PNG.

Format: 1920 × 1080, 60 fps, exact 120 s. Textele sunt în română. Fără narator. Sunt incluse efectele sonore; fișierul Poker Face nu a fost primit și piesa nu este inclusă.

## Reexportare

Python 3.12+, FFmpeg în PATH:

```sh
python -m pip install numpy pillow opencv-python-headless
python build_fluid.py --project . --manifest edit-fluid.json
```

Pentru previzualizări:

```sh
python build_fluid.py --project . --manifest edit-fluid.json --preview
```

Textele, timpii și căile sunt editabile în `edit-fluid.json`. `build_film.py` furnizează utilitarele grafice comune; montajul acestei revizii este în `build_fluid.py`. Tranzițiile suprapun 0,6 s de video continuu. Fiecare sursă, cu excepția finalului, conține acest interval suplimentar.

## Muzică

Copiază filmul descărcat în acest folder sau randează-l cu comanda de mai sus. După ce adaugi melodia:

```sh
python add_music.py --video GetFit-prezentare-fluida.mp4 --music "Poker Face.mp3" --start 0 --out GetFit-cu-muzica.mp4
```

Imaginea nu este reencodată la adăugarea muzicii.

## Materiale

- `interface`: secvențe reale complete ale aplicației, convertite la 60 fps pentru fluiditate; fără decupaje din viewport.
- `intro`, `food`: tranzițiile între telefonul din joc și aplicație.
- `game`: fragmentele utilizatorului folosite în montaj, cu rezerva de tranziție.
- `assets`: siglă, identitate, fonturi cu licență și efecte sonore.
- `date-demonstrative`: date fictive, izolate, folosite pentru demonstrarea motorului real. După trei antrenamente cu dificultate 9/10, recomandarea reduce 20 kg la 18 kg, din săptămâna 5, după acceptare.

Capitolele despre Progres, istoric, backup, platforme, teme și tehnică rămân eliminate din prezentare.
''')
if music.get('asset'):
    readme=DEST/'README.md'
    text=readme.read_text().replace(
       'Sunt incluse efectele sonore; fișierul Poker Face nu a fost primit și piesa nu este inclusă.',
       'Sunt incluse efectele sonore și melodia furnizată de utilizator: **Rui Da Silva — Touch Me (KREAM Extended Remix)**. Fragmentul începe la 30,952381 s din piesă; intensificarea muzicii coincide cu secvența de exerciții. Muzica este atenuată în tranzițiile cu telefonul și se stinge în ultimele două secunde.')
    text=text.replace('Copiază filmul descărcat în acest folder sau randează-l cu comanda de mai sus. După ce adaugi melodia:',
       'Reexportarea produce automat și `GetFit-prezentare-cu-muzica.mp4`. Pentru a schimba numai sunetul, folosește filmul cu efecte din folder sau versiunea fără muzică descărcată anterior:')
    text=text.replace('--music "Poker Face.mp3" --start 0','--music "assets/TouchMe-KREAM.mp3" --start 30.952381')
    readme.write_text(text)
archive=ART/('GetFit-montaj-cu-muzica-editabil.zip' if music.get('asset') else 'GetFit-montaj-fluid-editabil.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(DEST.rglob('*')):
        relative=p.relative_to(DEST)
        if p.is_file() and not {'review','__pycache__'}.intersection(relative.parts):
            if p.parent==DEST and p.suffix=='.mp4':continue
            z.write(p,Path(DEST.name)/relative)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
print(archive,archive.stat().st_size,flush=True)
