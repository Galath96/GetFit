# Prototip: genuflexiuni cu greutatea corpului

Un singur exemplu pentru alegerea stilului înainte de pregătirea materialelor pentru toate cele 74 de exerciții. Catalogul și interfața aplicației nu sunt modificate.

Modelul este 3D stilizat, construit procedural în Blender, fără filmări, texturi sau modele externe. Nu reprezintă o persoană reală. Este un prototip schematic, nu un avatar anatomic profesional și nu un material deja aprobat de un antrenor.

## Reproducere

Necesită Blender 4.3+, FFmpeg cu libx264/drawtext și fontul DejaVu Sans. Activele rezultate sunt în `/workspace/artifacts/exercise-squat`, iar clipurile finale în `/workspace/artifacts`.

```bash
MESA_SHADER_CACHE_DIR=/workspace/.getfit-build/mesa-exercise blender --background --threads 5 --python media_prototypes/squat/render.py
python media_prototypes/squat/export.py
```

96 de cadre la 24 fps, 768 × 960 px. Cameră și tălpi fixe. Mișcarea este deterministă, cu coborâre, pauză scurtă și revenire pe aceeași traiectorie. Cadrele cu poziții identice sunt reutilizate exact; nu se generează cadre intermediare prin AI sau optical flow. GIF-ul se repetă continuu; MP4 păstrează mai bine culorile și este recomandat pentru integrarea ulterioară în aplicație.

## Verificări și limite

Înainte de randare se verifică toate pozițiile: lungimea femurului și tibiei, poziția tălpilor, separarea genunchilor și distanțele dintre anvelope conservatoare pentru segmente neadiacente. Segmentele care se unesc anatomic (de exemplu coapsă/gambă la genunchi) sunt excluse de la testul de separare. Parametrii și verificările sunt exportate în `geometry-checks.json`.

Aceste verificări geometrice nu sunt un motor de biomecanică și nu validează clinic execuția. Nu garantează lipsa oricărui defect într-un viitor model uman diferit. Pentru utilizarea finală, pozițiile, amplitudinea, ritmul și camera trebuie revizuite de un antrenor. Numele și instrucțiunea exercițiului provin din catalogul GetFit (`squat`).

Pentru o serie fotorealistă de calitate constantă este preferabilă o filmare proprie/licențiată, cu corpul și echipamentul vizibile integral, cameră fixă, lumină constantă și 2–3 repetări lente. Pentru o serie 3D realistă sunt necesare un model uman cu schelet și skinning corecte, drepturi de folosire și referințe de mișcare validate. Un generator de imagini statice nu produce singur un GIF cu anatomie și continuitate garantate.

## Rezultatul verificat — 22 noiembrie 2026

- GIF: 96 de cadre, 4.000 ms, buclă infinită; primul și ultimul cadru decodat sunt identice.
- MP4: 768 × 960, 24 fps, 96 de cadre, 4 secunde, fără audio.
- Randate 36 de poziții unice; pozițiile identice sunt copiate fără interpolare.
- Toate cele 96 de poziții trec verificările geometrice; distanța minimă între anvelopele neadiacente este aproximativ 6,86 cm în acest model.
- Dimensiuni: GIF 4.540.695 octeți; MP4 289.694 octeți. Ambele sunt exportate din cadrele PNG originale, separat.
- Inspecție vizuală a poziției inițiale și de coborâre; verificările nu constituie aprobarea tehnicii de către un antrenor.
