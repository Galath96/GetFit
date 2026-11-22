# GetFit 1.1.0 — fotografii pe toate paginile

Actualizare vizuală din 23 noiembrie 2026: patru fotografii originale în același stil editorial, cu panouri comune și fundaluri discrete. Paleta, navigarea, cele două teme, profilurile locale și funcțiile programului sunt păstrate. Fotografiile sunt incluse offline (aproximativ 580 KB).

Repere vizuale: [Acasă, temă luminoasă](photographic-desktop.png), [Generează, temă întunecată](photographic-generate.png), [Profiluri pe telefon](photographic-mobile.png). Acestea sunt capturi din aplicația funcțională, cu date de verificare.

## Instalare

- Windows: închide complet GetFit înainte să pornești versiunea nouă. Extrage arhiva într-un folder separat și deschide `GetFit.exe`. Aplicația folosește aceeași identitate și același spațiu de stocare al utilizatorului.
- Alternativă Windows prin script Python: pune `instaleaza_getfit_1_1_0.py` lângă `Retete_fitness.docx` și rulează-l. Scriptul pregătește un folder nou și folosește runtime-urile oficiale; aplicația rămâne offline după instalare. Python este necesar pentru acest instalator, nu pentru utilizarea GetFit.exe.
- Android: instalează APK-ul peste versiunea existentă, fără dezinstalare sau ștergerea datelor. Pachetul este `ro.getfit.app`, cod 4, versiunea 1.1.0, semnat cu aceeași cheie locală existentă. Include tipul MIME pentru imaginile WebP. Nu cere permisiunea INTERNET.

## Verificare

- 3 teste de browser existente: parcurs offline complet, PIN, programe, jurnal, alimentație, export/import și navigare mobilă/temă.
- 5 teste pentru pictograme și transfer, inclusiv reconstrucția exactă a fiecărui octet din APK-ul semnat cu instalatorul livrat.
- 7 teste Node pentru alimentație și pornirea Windows cu păstrarea profilurilor.
- 33 de vederi verificate în Chromium: profiluri, alegerea programului și toate paginile principale la 1440 și 390 px, în ambele teme, cu rețeaua oprită. Fără erori JavaScript, cereri externe sau depășiri orizontale; fotografiile se decodează local.
- Verificate integritatea activelor, CRC-urile arhivelor, includerea identică a CSS/JS/fotografiilor în pachetele Windows/Android și semnătura APK.

Construirea și testele au rulat pe Linux; verificarea interfeței folosește dimensiuni de PC/telefon în browser, nu un telefon fizic sau execuția pe Windows.

Modelul 3D aprobat este păstrat în `design/approved-models/athlete-v1/`, separat de activele aplicației. Copiile și amprentele sale au fost verificate după actualizare.
