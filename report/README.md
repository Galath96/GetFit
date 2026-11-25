# Raportul proiectului GetFit

Raport complet în limba română pentru Martînov Maxim, Volcanova Sabina și
Nichifor Valeria, TI-251. Coordonator: Muntean Mihai, asist. univ. Titlul și
datele copertei au fost confirmate de utilizator la 25.11.2026.

`manuscript.md` este textul academic. `sources.json` este biblioteca CSL JSON
importabilă în Zotero. Trimiterile folosesc stilul oficial IEEE, prin
citeproc-js. DOCX conține câmpuri Zotero cu metadate încorporate, un cuprins
automat, marcaje și formule OMML editabile.

## Dovezi și limite

Au fost executate 120 de rulări ale optimizatoarelor în procese separate:
P1/P2/P3, buget 100, câte 10 seed-uri/metodă; suplimentar P2, bugete 30 și 60,
câte 5 seed-uri/metodă. Subsetul de 100 din studiul sensibilității folosește
aceleași 5 seed-uri. Au trecut 112 teste Python și 7 teste Node.js.
Rezultatele principale și manifestul codului sunt în `results/`; toate
rulările JSONL și manifestele sunt livrate în arhiva raportului.

Măsurătorile sunt CPython cu tracemalloc în Linux, nu latențe Android sau
Windows. Capturile folosesc date fictive. Rezultatele nu validează efecte
medicale sau sportive. Producția aplicației nu a fost modificată pentru raport.

Actualizarea câmpurilor cu Word și pluginul Zotero nu a fost executată în
mediul cloud. Structura câmpurilor, metadatele, stilul și compatibilitatea
referințelor încorporate au fost verificate. Ghidul livrat explică importul
bibliotecii și actualizarea finală prin Zotero → Refresh.

## Construire în mediul de redactare

Scripturile folosesc explicit căile de intrare din mediul de lucru. Nu sunt
un instalator pentru aplicație. Necesită Python cu python-docx, lxml,
PyMuPDF, Pillow, numpy și matplotlib, Pandoc, LibreOffice și citeproc-js.

1. `run_evidence.py`, rulat cu interpreterul proiectului, colectează loturile
   prin CLI-ul existent `scripts.run_benchmarks`. Nu suprascrie experimente.
2. `prepare_assets.py` calculează statisticile și generează graficele din
   fișierele reale, schemele și montajele capturilor interfeței.
3. `citations.cjs` aplică stilul IEEE bibliotecii și succesiunii citărilor.
4. `build_report.py` construiește DOCX pe coperta originală, fără conversie
   înapoi din LibreOffice. `toc-pages.json` păstrează numerele verificate în PDF.
5. Se exportă PDF separat; se actualizează cache-ul cuprinsului din marcajele
   PDF și se reconstruiește până când paginația rămâne stabilă.
6. `verify_report.py` verifică formatarea de bază, câmpurile, sursele,
   numerele din cuprins, paginația și perechile tabel–grafic.

DOCX rămâne fișierul editabil principal. PDF este verificarea vizuală a
versiunii livrate; pentru el s-au folosit fonturi substitutive cu metrici
apropiate, în timp ce DOCX cere explicit fonturile din cerințe.
