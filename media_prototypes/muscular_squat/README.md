# Genuflexiuni — model uman cu musculatură

Înlocuiește manechinul geometric din `../squat` cu un corp uman continuu, generat în MPFB/MakeHuman. Păstrează curba temporală aprobată: coborâre, pauză scurtă, revenire și pauză în picioare. Modelul are morphuri pentru musculatura pieptului, spatelui, brațelor, abdomenului și coapselor, un schelet cu 53 de oase și ponderile de deformare furnizate de MPFB. Pantalonii, ochii, materialele și iluminarea sunt pregătite în scriptul de randare.

Acesta este un exemplu pentru alegerea modelului. Nu modifică interfața, catalogul, baza de date sau instalatoarele GetFit. Exemplul anterior rămâne disponibil separat.

## Sursa și drepturile modelului

- Sursă oficială: <https://github.com/makehumancommunity/mpfb2>.
- Revizia sursei, din comentariul ZIP-ului oficial: [`650c5c53bd6989a8ac264f31fa1d11d4a0c7bd8a`](https://github.com/makehumancommunity/mpfb2/tree/650c5c53bd6989a8ac264f31fa1d11d4a0c7bd8a).
- Arhiva folosită: <https://codeload.github.com/makehumancommunity/mpfb2/zip/refs/heads/master>, descărcată la 22 noiembrie 2026.
- SHA-256 al arhivei: `97421cffe2217d5209c239ea2e15ea81fe79a81ce00d08f6e9d810096c810d3d`.
- Meshul, morphurile și rigul: **CC0 1.0 Universal**, conform [licenței activelor](LICENSE.ASSETS.md), copiată din distribuția oficială.
- Codul extensiei MPFB este GPLv3 și este folosit doar ca unealtă de creare, din cache-ul de build. Nu este inclus în aplicația GetFit. Secțiunea D a licenței oficiale MPFB precizează că modelele și randările rezultate sunt datele utilizatorului, fără revendicări asupra lor din partea MakeHuman.

## Reproducere

Necesită Blender 4.3+, FFmpeg cu libx264/drawtext și fontul DejaVu Sans. Arhiva MPFB se extrage în `/workspace/.getfit-build/human-model`, cu directorul `mpfb2-master/src/mpfb` prezent. Directorul de ieșire este `/workspace/artifacts/exercise-squat-muscular`.

```bash
XDG_CONFIG_HOME=/workspace/.getfit-build/blender-config BLENDER_USER_CONFIG=/workspace/.getfit-build/blender-user blender --background --threads 5 --python media_prototypes/muscular_squat/create_model.py
MESA_SHADER_CACHE_DIR=/workspace/.getfit-build/mesa-exercise blender --background --threads 5 --python media_prototypes/muscular_squat/render.py -- --validate-only
MESA_SHADER_CACHE_DIR=/workspace/.getfit-build/mesa-exercise blender --background --threads 5 --python media_prototypes/muscular_squat/render.py
python media_prototypes/muscular_squat/export.py
```

Pentru două imagini de control, în locul randării complete: `render.py -- --preview`. Extensia MPFB nu este necesară la randare după crearea fișierului `human-base.blend`.

Ieșiri finale: `GetFit-genuflexiuni-model-muscular.gif`, `GetFit-genuflexiuni-model-muscular.mp4` și imaginea `GetFit-genuflexiuni-model-muscular-poster.png` în `/workspace/artifacts`. GIF-ul și MP4-ul sunt exportate separat din aceleași PNG-uri originale. MP4 păstrează mai bine nuanțele pielii și este preferabil pentru integrarea ulterioară în aplicație.

## Verificare

96 de cadre la 24 fps, 768 × 960 px, un ciclu de 4 secunde. Pozițiile identice sunt reutilizate exact, fără interpolare AI sau optical flow. Camera rămâne fixă.

La toate cele 96 de poziții se verifică pozițiile fixe ale oaselor tălpilor, lungimile constante ale oaselor și separarea genunchilor. Genunchii sunt aliniați lateral cu gleznele. `--validate-only` verifică suplimentar nivelul inferior al meshului evaluat în poziția inițială, intermediară și de jos; abaterea față de podea este sub un milimetru în aceste poziții. Rezultatele pe cadre se salvează în `motion-checks.json`.

Curba temporală este identică celei din exemplul aprobat, verificată în 1001 de momente ale ciclului. Adaptarea la proporțiile noului corp schimbă pozițiile absolute ale articulațiilor. Verificările nu sunt un test complet de intersecții ale suprafețelor și nu constituie validare biomecanică sau aprobarea unui antrenor.

## Rezultatul verificat — 22 noiembrie 2026

- 36 de poziții distincte randate, 96 de cadre în fiecare export.
- GIF: 768 × 960, 4 secunde, repetare infinită, primul și ultimul cadru decodat identice; 3.744.031 octeți.
- MP4: H.264, 768 × 960, 24 fps, 4 secunde, 96 de cadre confirmate prin decodare, fără audio; 231.746 octeți.
- Eroarea maximă de poziție a oaselor tălpilor: sub 0,001 mm; eroarea maximă de lungime a oaselor: sub 0,001 mm. Distanța dintre centrele genunchilor rămâne aproximativ 35,8 cm.
- Inspectate vizual poziția inițială, coborârea intermediară, poziția de jos și posterul final. Detaliile exporturilor și amprentele fișierelor sunt în `verification.json`, lângă cadrele originale.
