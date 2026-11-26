# Animațiile exercițiilor — GetFit 1.2.0

Catalogul activ conține 47 de exerciții cu animații locale. Au fost examinate
82 de fișiere MP4 furnizate de utilizator la 26.11.2026. S-au comparat
mișcarea și echipamentul, nu numai numele fișierului. Mișcările diferite nu
au fost transformate în exerciții noi pentru a justifica folosirea unui clip.

Fișierele H.264 sunt copiate fără recodificare, cu sunetul eliminat și cu
indexul MP4 mutat la început pentru redare locală. Previzualizările sunt
cadre din aceleași fișiere. `exercise-media.json` păstrează proveniența și
amprentele SHA-256; nu declară o licență media neverificată.

În interfață, animația este în detaliile exercițiului, în catalog, program
și formularul de antrenament. Redarea este repetată, fără sunet, cu pauză
disponibilă. Clipurile închise sau în afara ecranului nu continuă redarea.
Preferința de mișcare redusă oprește pornirea automată. Fișierele sunt
incluse în pachetele Windows și Android; nu există cereri către site-uri video.

Din catalogul principal au fost retrase 27 de mișcări fără o animație
corespunzătoare. Definițiile lor descriptive rămân exclusiv pentru citirea
programelor și jurnalelor vechi. Nu sunt afișate în catalog și nu sunt
eligibile pentru generare. Un program vechi este semnalat în interfață;
prescripțiile și istoricul nu sunt șterse sau rescrise automat.

Rutina de încălzire de cinci minute rămâne cea existentă. Rolurile și
instrucțiunile sale nu au fost schimbate pentru a le potrivi unor clipuri
care arată alte mișcări. Fișierele de încălzire fără corespondent verificat
nu sunt prezentate sub instrucțiuni incompatibile.

## Scurte corecții de asociere

- `mentinere_izometrica_de_triceps.mp4` arată flotări dinamice la sol;
  a fost asociat cu `pushup`, nu cu o menținere izometrică.
- `presiune_pallof_la_cablu.mp4` folosește o bandă ancorată lateral;
  a fost asociat cu `band_core`, nu cu varianta la cablu.
- `extensii_de_triceps_cu_aparat.mp4` arată flexia cotului pentru biceps;
  nu este asociat cu un exercițiu de triceps.
- Fluturările la aparat și ridicările de picioare nu au un corespondent
  în catalogul inițial; nu au fost adăugate ca exerciții noi.

Pentru SQLite, `scripts.init_db` permite migrarea explicită a catalogului
`demo-1` la `media-1`, verificând datele inițiale. Profilurile și istoricul
nu sunt modificate. Pentru aplicația de dispozitiv, IndexedDB și PIN-urile
folosesc același nume de aplicație, origine și format ca înainte.
