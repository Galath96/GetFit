# Personaj GetFit finisat — vederi statice

Modelul uman MakeHuman/MPFB este finisat pentru alegerea aspectului înainte de adaptarea animațiilor. Sunt pregătite un portret și vederi din față, profil și spate. Nu se schimbă interfața, datele sau instalatoarele aplicației.

## Ce s-a adăugat

- Tunsoare scurtă castanie: bază proiectată pe suprafața reală a capului și 14.500 de fire individuale, cu margine difuză și direcție de pieptănare.
- Două sprâncene, cu bază difuză și câte 650 de fire; 56 de gene superioare discrete.
- Irisuri cu variații de culoare și materiale de ochi finisate. Proporțiile irisului sunt ajustate în jurul centrului propriu al fiecărui ochi.
- Piele cu nuanțe regionale pentru buze, urechi, unghii și piept, variații procedurale de culoare și rugozitate, pori fini și dispersie subsuperficială. Acestea sunt materiale procedurale, nu texturi fotografice scanate.
- Profil corporal mai definit, relief abdominal discret și o expresie facială ușor relaxată. Modelul păstrează rigul cu 53 de oase.
- Pantaloni sport cu material textil procedural, cusături și emblema GetFit cu două linii în culorile aprobate. Trunchiul rămâne vizibil pentru demonstrarea mișcărilor.
- Poziție statică de prezentare cu brațele coborâte, lumină de studio și exporturi de rezoluție mare.

Părul, sprâncenele, genele, materialele și detaliile vestimentare sunt construite în script, fără achiziții sau active comerciale. Corpul, morphurile și rigul provin din aceeași distribuție oficială MPFB folosită anterior: revizia `650c5c53bd6989a8ac264f31fa1d11d4a0c7bd8a`, active CC0. Vezi [proveniența](../muscular_squat/README.md) și [licența activelor](../muscular_squat/LICENSE.ASSETS.md).

## Reproducere

Sunt necesare Blender 4.3+, cache-ul MPFB documentat în prototipul anterior și Pillow pentru planșa de verificare.

```bash
XDG_CONFIG_HOME=/workspace/.getfit-build/blender-config BLENDER_USER_CONFIG=/workspace/.getfit-build/blender-user blender --background --threads 5 --python media_prototypes/muscular_squat/create_model.py -- --definition --output /workspace/artifacts/athlete-model
MESA_SHADER_CACHE_DIR=/workspace/.getfit-build/mesa-exercise blender --background --threads 5 --python media_prototypes/athlete_model/build.py -- --final
.venv/bin/python media_prototypes/athlete_model/review_sheet.py
```

Fără `--final` se randează un portret de control la rezoluție redusă. `--front-preview` randează în schimb vederea din față. Opțiunile noi din scripturile prototipului anterior sunt opționale; valorile implicite pentru acesta sunt păstrate.

Rezultatele sunt în `/workspace/artifacts/athlete-model`: `portret.png` (1200 × 1500), `fata.png`, `lateral.png`, `spate.png` (1200 × 1600) și `GetFit-personaj-finisat.blend`. Fișierul Blender conține geometria și materialele procedurale; nu depinde de fotografii sau texturi externe. MPFB este necesar la generarea corpului, nu pentru deschiderea scenei finale. Planșa de verificare este `/workspace/artifacts/GetFit-personaj-detaliat.png`.

Acest pas verifică aspectul static. Animația anterioară rămâne separată; deformarea tuturor detaliilor noi în mișcare va fi verificată la etapa următoare.

## Verificat — 22 noiembrie 2026

Cele patru PNG-uri au fost decodate și verificate la rezoluțiile indicate; planșa are 2400 × 1080 px. Au fost inspectate vizual toate vederile și planșa. Scena salvată se redeschide în Blender, păstrează cele 53 de oase, 14.500 de fire de păr, 1300 de fire de sprâncene și 56 de gene, cu detaliile capului atașate rigului. Au fost verificate pozițiile irisurilor și absența dependențelor de imagini externe. Rapoartele `scene-verification.json` și `files-verification.json` sunt lângă exporturi. Scripturile trec verificările Ruff și compilarea Python.
