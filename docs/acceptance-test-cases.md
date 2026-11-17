# Scenarii de acceptanță GetFit

Acestea sunt cazurile de acceptanță ale versiunii complete. Un subset este implementat și verificat în prototip; rezultatele reale sunt în [verification.md](verification.md). Nu toate cazurile de mai jos sunt finalizate. AC-urile se referă la project-specification.md.

| Caz | Pregătire și acțiune | Rezultat așteptat | AC |
| --- | --- | --- | --- |
| T01 | Înregistrare cu e-mail valid și parolă de 12+ caractere; logout/login | cont unic, sesiune validă, logout invalidează tokenul | AC01 |
| T02 | Alt cont cere planul/exportul/jobul/progresul primului | 404, fără date în răspuns | AC01, AC11 |
| T03 | POST/PUT/DELETE fără CSRF sau cu token din altă sesiune | 403, starea nu se schimbă | AC11 |
| T04 | Profil cu frecvență 4 și numai 3 zile; apoi corectare | eroare pe câmp, fără salvare parțială; apoi salvare reușită | AC02 |
| T05 | Preferință și excludere pe același exercițiu; NaN în ponderi | 422 cu câmpuri explicate; nu se pornește job | AC02 |
| T06 | Profil cu risc serios declarat | avertisment și generare blocată; istoric/catalog accesibile | AC14 |
| T07 | Scenariu fezabil pentru fiecare mediu, rulat cu SA/TS/ACO | 9 planuri valide, fără echipament implicit indisponibil | AC03, AC04, AC05 |
| T08 | Verificare durată manuală cu item unilateral și 3 serii | două părți contabilizate; numai două pauze între serii | AC05 |
| T09 | Forțare depășire timp, duplicat familie și exercițiu exclus | încălcări structurate; plan invalid niciodată recomandat | AC05 |
| T10 | Scorul numeric exemplificat în algorithms.md | 80,75 valid; −919,25 cu severitate 1; suma contribuțiilor corectă | AC06 |
| T11 | Repetă același algoritm/config/seed/snapshot | același plan, scor, istoric numeric; timp și memorie pot diferi | AC07 |
| T12 | Înlocuiește sau mută item și repară planul | sursa/profilul nemodificate; respectarea limitelor sau invalid explicit | AC04, AC05 |
| T13 | RNG controlat în SA cu delta negativ și două praguri | acceptare/respingere conform exp(delta/T); best valid păstrat | AC04 |
| T14 | Revenire imediată TS, expirare și vecin tabu mai bun global | revenire blocată, expirare corectă, aspirație numai la îmbunătățire validă | AC04 |
| T15 | ACO cu feromoni/euristici cunoscute, apoi evaporare/depunere | probabilități normalizate, toate cheile evaporate, scor mai bun depune mai mult | AC04 |
| T16 | Buget B mic și vecinătate/colonie mai mare decât restul | niciun apel B+1, evaluările inițiale/invalide incluse | AC04, AC09 |
| T17 | Comparație rapidă cu trei rezultate și o rulare fără plan valid | tabel complet, câștigător numai dintre valide, eșecul vizibil | AC08 |
| T18 | Salvare plan, modificare profil/catalog, recitire și export | snapshot identic, etichetă profil vechi, JSON round-trip valid | AC10 |
| T19 | Introduce/corectează/șterge progres; zero date inițiale | istoricul reflectă CRUD; grafic gol explicat fără puncte fictive | AC10 |
| T20 | Șterge plan, apoi profil, apoi cont separat pe fixtures | jurnal păstrat fără legătură la plan; ștergerea profilului elimină datele definite; contul șters revocă sesiuni | AC02, AC11 |
| T21 | Lot smoke 3 algoritmi × 3 seed-uri, 100 evaluări | 9 rulări distincte, manifest și grafice din lotul curent | AC09 |
| T22 | Agregă rulări cu hash de catalog sau ponderi diferite | lot respins ca incompatibil; nu se calculează o medie comună | AC09 |
| T23 | Benchmark cu erori, 0 și 1 scor valid | rate de succes corecte; medii/std indisponibile unde nu au sens | AC09 |
| T24 | Catalog cu imagine/video lipsă | mesaj explicit în română, fără URL inventat sau media ruptă | AC14 |
| T25 | Instalare curată, migrare, seed de două ori, pornire | fără dubluri/pierdere conturi; health ready și flux funcțional reale | AC12 |
| T26 | Anulează job și repornește aplicația cu alt job rămas running | anulare/interrupted vizibile; fără rezultat final fabricat | AC08, AC12 |
| T27 | Rulează suita completă și raportul final | numere reale passed/failed/skipped; 0 teste nu înseamnă succes | AC13 |

## Acoperirea funcționalităților cerute

1. Înregistrare/autentificare: T01–T03.
2. Creare profil: T04.
3. Actualizare/ștergere profil: T04, T18, T20.
4. Obiective și preferințe: T05, T07.
5. Mediu și echipament: T07, T09.
6. Frecvență și durată: T04, T08, T09.
7. Generare cu un algoritm: T07, T11, T13–T16.
8. Toți algoritmii: T17.
9. Program pe zile: T07–T09, verificare vizuală în browser.
10. Scor explicat: T10.
11. Tabele și grafice comparative: T21–T23.
12. Salvare programe: T18.
13. Înregistrare progres: T19.
14. Istoric progres: T19, T20.
15. Încălzire: T07–T09.
16. Materiale demonstrative: T24, verificarea provenienței catalogului.
17. Sugestii alimentare: verificare editorială a paginii /nutrition; conținut educativ, fără diete medicale.

Testarea vizuală finală verifică formularele, calendarul și tabelele la 360 px și desktop, navigarea cu tastatura și textele în română. Nu substituie testele algoritmice sau cererile funcționale.
