# GetFit 1.1.1 — logo 06 și pornire

Identitatea 06 aleasă de utilizator este aplicată în antet, subsol, ecranul de pornire, favicon și pictogramele native Windows/Android. Toate folosesc aceeași geometrie vectorială, cu paleta existentă. Fotografiile, tema, profilurile și funcțiile aplicației sunt păstrate.

Pornirea normală durează aproximativ 2 secunde, inclusiv tranziția către profiluri/PIN. Începe cu GF, urmează GetFit și estomparea. Tema salvată este aplicată înainte de primul cadru. Intro-ul nu reapare la navigare sau schimbarea profilului. Modul de mișcare redusă arată marca static și scurtează așteptarea. Un mecanism de rezervă permite reîncercarea dacă modulul principal nu se încarcă.

## Verificări

- 5 teste pentru durata normală, ambele teme, profiluri/PIN, lipsa repetării, mișcarea redusă și recuperarea după eșecul modulului principal.
- Parcursul offline complet existent, tema și meniul mobil: 3 teste de browser trecute.
- Pictograme și transfer: 5 teste trecute, inclusiv pictograma efectivă în executabil și reconstrucția exactă a APK-ului semnat din instalator.
- 7 teste Node pentru pornirea Windows și alimentație.
- 33 de vederi offline verificate la dimensiuni de PC și telefon, în ambele teme, fără overflow, cereri externe sau erori JavaScript.
- SVG/PNG/ICO inspectate vizual; verificări Ruff, Prettier și sintaxă JavaScript.

Pachetele au fost construite pe Linux, cu semnătura Android verificată. Verificările vizuale și clipurile folosesc Chromium, nu execuția pe un telefon fizic sau pe Windows.

## Actualizare

Închide GetFit pe Windows înainte să pornești versiunea nouă. Instalatorul Python folosește documentul `Retete_fitness.docx` pentru fotografiile rețetelor și pregătește un folder nou; runtime-ul aplicației nu necesită Python. Android are aceeași identitate `ro.getfit.app`, cod 5, versiunea 1.1.1, cu aceeași cheie locală: instalează APK-ul peste versiunea existentă, fără dezinstalare sau ștergerea datelor.

Modelul 3D aprobat rămâne arhivat separat și nu este modificat în această actualizare.

Înregistrările de control au măsurat 2001 ms pentru pornirea luminoasă desktop și aproximativ 2000,2 ms pentru tema întunecată la dimensiunea telefonului. Capturile sunt în `logo06/pornire-desktop.png`, `logo06/pornire-telefon.png`, `logo06/aplicatie-desktop.png` și `logo06/aplicatie-telefon.png`. Clipurile de prezentare includ și vederea aplicației de după tranziție.
