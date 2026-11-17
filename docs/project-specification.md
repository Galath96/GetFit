# GetFit — specificație funcțională și de domeniu

Stare: specificație pentru implementare, versiunea 1.0, 20 octombrie 2026.
Acest document descrie comportamentul propus; nu certifică funcționalități implementate.
Cerințele originale sunt păstrate integral în [requirements-original.md](requirements-original.md).

## 1. Scop și limite

GetFit generează și compară programe săptămânale de antrenament folosind trei implementări independente: Simulated Annealing (SA), Tabu Search (TS) și Ant Colony Optimization (ACO). Componenta algoritmică este contribuția principală a proiectului de an la „Analiza și proiectarea algoritmilor”.

Echipă: Martînov Maxim, Volcanova Sabina și Nichifor Valeria, TI-251.

Versiunea 1 este o aplicație web în română, destinată adulților, cu conturi locale, o bază demonstrativă de exerciții și stocare SQLite. Funcționează local fără servicii comerciale sau chei API. Nu include plăți, rețea socială, dispozitive wearable, antrenor AI, diagnostic ori prescriere alimentară. Recuperarea parolei prin e-mail și autentificarea socială rămân extinderi; interfața nu va afișa butoane pentru funcții inexistente.

## 2. Fluxuri și ecrane

1. **Înregistrare/autentificare:** e-mail unic, parolă și confirmare; apoi formular de profil. Mesajele pentru autentificare eșuată nu dezvăluie existența contului.
2. **Profil:** date personale, obiectiv, nivel, calendar, mediu, echipament, priorități, preferințe, excluderi, limitări. Formularul explică fiecare câmp și validează conflictele înainte de salvare.
3. **Catalog:** căutare după nume și filtrare după grupă, nivel, tip, mediu și echipament; pagină cu descriere, instrucțiuni, observații și media disponibilă. Filtrele pot afișa numai exercițiile eligibile profilului.
4. **Generator:** alegerea SA/TS/ACO sau „Compară toate”, seed și configurație simplă/avansată. Se afișează bugetul, progresul real, anularea și erorile explicite.
5. **Program:** calendar luni–duminică, încălzire, exerciții ordonate, serii, repetări/secunde, pauze, durată și grupe. Scorul este explicat pe componente. Zilele libere sunt vizibile.
6. **Comparație rapidă:** o rulare din fiecare algoritm; tabel cu validitate, scor, evaluări, timp, memorie și convergență. Câștigătorul este etichetat „cel mai bun rezultat din această comparație”, fără concluzie generală despre algoritm.
7. **Programe salvate:** salvare explicită, listă, vizualizare, export JSON/CSV și ștergere. O modificare de profil marchează planurile anterioare drept generate pentru un profil mai vechi.
8. **Progres:** jurnal de sesiuni, greutate opțională, serii/repetări/încărcare efective și efort perceput; istoric și grafice din înregistrări reale.
9. **Experimente:** scenarii, parametri și buget, rulări repetate, tabel agregat și grafice, export CSV/JSON. Disponibile utilizatorului pentru propriile date și prin CLI pentru scenarii sintetice.
10. **Alimentație:** informații educative generale despre hidratare, regularitate, surse variate de nutrienți și recuperare; fără calorii prescrise, suplimente obligatorii sau promisiuni de slăbire.
11. **Setări:** schimbarea parolei, ștergerea profilului, ștergerea contului cu confirmare explicită și parolă curentă.

## 3. Intrări și validări

Limitele de mai jos sunt decizii de proiect pentru versiunea demonstrativă, nu recomandări medicale. Constantele apar într-un singur modul versionat, nu sunt repetate în algoritmi.

| Câmp | Regulă concretă |
| --- | --- |
| Vârstă | întreg 18–80; în afara intervalului nu se generează plan |
| Sex | opțional: feminin, masculin, nespecificat; fără multiplicator de dificultate |
| Masă / statură | 30–250 kg / 120–230 cm; valori finite, cel mult o zecimală |
| Obiectiv | forță, hipertrofie, condiție fizică generală, susținerea controlului greutății |
| Nivel | începător, intermediar, avansat; declarat de utilizator |
| Zile disponibile | subset distinct din luni–duminică, minimum una |
| Frecvență | 1–6 sesiuni/săptămână, cel mult numărul zilelor disponibile |
| Durată | 15–120 minute pentru fiecare zi disponibilă; implicit 45 |
| Mediu | sală, acasă cu echipament minim, acasă fără echipament |
| Echipament | mulțime explicită; sala nu presupune automat orice aparat |
| Priorități | 0–3 din cele 8 grupe definite mai jos; ponderi egale între priorități |
| Preferate/excluse | ID-uri existente, fără suprapunere; excluderea este obligatorie |
| Limitări | etichete structurate și observație liberă de maximum 1.000 caractere |

Grupe standard: piept, spate, umeri, cvadricepși, lanț posterior, biceps, triceps, trunchi. Lanțul posterior include fesieri și ischiogambieri în această versiune. Catalogul poate afișa subgrupe, dar scorul folosește aceste opt categorii.

Obiectivul „susținerea controlului greutății” înseamnă activitate și consecvență; aplicația nu pretinde că prezice pierderea de greutate. Vârsta, sexul, masa și statura sunt date de profil/progres și verificări de eligibilitate; nu justifică automat un efort mai mare sau mai mic. Adaptarea efortului folosește nivelul, timpul, preferințele și limitările declarate.

Schimbarea mediului cere reconfirmarea echipamentului incompatibil. Pentru „fără echipament” este permis numai echipamentul `bodyweight`; acesta reprezintă lipsa unui obiect extern. O saltea este opțională, nu o cerință implicită. O bară de tracțiuni este echipament și nu apare la „fără echipament”.

Limitările structurate inițiale sunt: fără sărituri, fără impact, fără sprijin pe încheieturi, fără mișcări deasupra capului, fără flexie profundă a genunchiului, fără încărcare axială. Etichetele sunt potriviri conservatoare cu metadatele exercițiilor, fără diagnostic automat din text. Un exercițiu fără metadate suficiente pentru o limitare activă este neeligibil. Observațiile libere sunt afișate ca neinterpretate; nu se promite că algoritmul le-a luat în calcul.

Declararea bolilor cronice, factorilor de risc sau limitărilor serioase activează mesajul de consultare a unui medic/antrenor calificat și oprește generarea automată în versiunea 1. Vizualizarea catalogului, istoricului și informațiilor generale rămâne disponibilă. Aplicația nu verifică și nu emite avize medicale.

## 4. Catalog și prescripții

Catalog demonstrativ țintă: cel puțin 72 exerciții principale distincte și 16 exerciții de încălzire, nu variante fictive pentru umplerea numărului. Distribuție minimă: 24 principale eligibile fără echipament, 24 suplimentare pentru echipament minim și 24 suplimentare pentru sală. Un exercițiu poate avea mai multe medii; numărătorile suplimentare se fac pe ID-uri distincte.

Fiecare grupă are minimum două opțiuni fără echipament. Variantele izometrice ușoare pentru spate/brațe sunt etichetate corect; nu sunt prezentate ca echivalente unei săli pentru forță/hipertrofie. Când oferta nu permite un echilibru bun, se afișează deficitul și scorul redus, fără a inventa exerciții sau a relaxa restricțiile.

Un exercițiu conține ID stabil, nume românesc, instrucțiuni, tip, grupe și coeficienți, dificultate 1–3, set de echipamente necesare simultan, medii, mișcare compusă/izolare, etichete de limitări, profiluri de prescripție și sursa datelor. Alternativele de echipament sunt variante separate, cu un `movement_family_id` comun. Aceste variante nu pot apărea împreună în aceeași sesiune.

Prescripțiile sunt discrete și independente de algoritm. Pentru exercițiile cu repetări, profilurile implicite sunt:

| Obiectiv | Serii principale | Repetări | Pauză între serii |
| --- | --- | --- | --- |
| Forță | 2–4 | 4, 6 sau 8 | 120 s |
| Hipertrofie | 2–4 | 8, 10 sau 12 | 90 s |
| Condiție generală | 2–3 | 10, 12 sau 15 | 60 s |
| Controlul greutății | 2–3 | 10, 12 sau 15 | 60 s |

Nivelul începător limitează la 3 serii/exercițiu; celelalte niveluri la 4. Se face intersecția cu intervalele proprii exercițiului. Un exercițiu temporizat are opțiuni 20, 30 sau 40 secunde/serie și pauză 45 secunde, restrânse de metadatele sale. Cardinalitățile și timpii sunt ipoteze educative explicite. Nu se calculează automat greutatea în kg ori 1RM. Utilizatorul poate nota încărcarea efectivă în jurnal.

Prescripția unui item are exact una dintre `repetitions` și `duration_seconds`; valori pozitive. Exercițiile unilaterale marchează `per_side=true`: două părți intră în calculul timpului, dar o serie bilaterală completată contează ca o serie în volum.

Fiecare prescripție permisă are o adecvare la fiecare obiectiv, în [0,1], în catalogul versionat. Valorile sunt euristice, documentate în date, nu rezultate clinice. Pentru obiectivul principal se folosesc prescripțiile cu adecvare ≥0,5; absența lor produce neeligibilitate, nu un scor inventat. Calitatea acestor etichete este o limitare declarată a experimentului.

Nu se inventează surse sau URL-uri. Media absentă este `null`, cu textul „Material demonstrativ indisponibil”. Imaginile locale necesită proveniență și licență; videoclipurile sunt linkuri externe verificate, fără încărcare automată. Placeholder-ele explicite pentru media sunt permise la livrarea versiunii 1; exercițiile, scorurile și graficele fictive nu sunt.

## 5. Timp, încălzire și volum

Toate calculele folosesc secunde întregi. Pentru itemul i:

`t_i = sets_i × work_seconds_i + (sets_i − 1) × rest_seconds_i + setup_seconds_i`.

Pentru repetări: `work_seconds = repetitions × seconds_per_rep × sides`; pentru durată: `duration_seconds × sides`. `sides` este 2 dacă prescripția este per parte, altfel 1. `seconds_per_rep` și `setup_seconds` sunt metadate pozitive ale exercițiului. Pauza dintre două exerciții principale este 30 s, distinctă de pauzele între serii. Nu se adaugă o pauză după ultimul exercițiu.

Încălzirea durează exact 300 s, incluzând tranzițiile: 120 s activare generală și trei blocuri de câte 60 s relevante pentru principalele mișcări ale zilei. Blocurile sunt alese determinist din catalog, filtrate după aceleași incompatibilități; nu sunt obligatorii sărituri sau alergare. Dacă nu se poate forma o încălzire validă, sesiunea nu este validă.

`session_seconds = 300 + sum(t_i) + 30 × (n_main − 1)`.

Limite de produs pentru sesiune: 2–8 exerciții principale distincte, maximum 18 serii pentru începător, 24 pentru intermediar, 28 pentru avansat; maximum 8 serii primare/grupă/sesiune. Încălzirea nu intră în volumul principal. O sesiune poate utiliza mai puțin decât timpul disponibil; umplerea excesivă nu este o cerință obligatorie. Ordinea canonică: încălzire, exerciții compuse, izolare, apoi temporizate de trunchi; în aceeași categorie ordinea este optimizabilă.

Numărul de sesiuni este exact frecvența cerută, pe zile distincte alese dintre cele disponibile. Timpul se verifică separat pe fiecare zi. Se generează o săptămână de referință luni–duminică, cu recuperare evaluată și între duminică și lunea următoare.

## 6. Restricții obligatorii și cazuri fără soluție

O soluție finală trebuie să respecte simultan: eligibilitatea profilului, zilele și frecvența, durata inclusiv încălzirea, mediul, toate echipamentele necesare, excluderile, limitările, dificultatea exercițiului ≤ nivelul utilizatorului, prescripțiile permise, limitele volumului și lipsa duplicatelor pe ID/familie în aceeași zi. Se interzic și referințele la exerciții inexistente.

Aceeași familie poate apărea în zile diferite. Recuperarea și volumul săptămânal sunt criterii de optimizare; ele nu transformă automat o soluție în invalidă. Prioritățile și preferințele nu pot anula restricțiile obligatorii.

Înainte de optimizare se verifică zilele utilizabile, existența încălzirilor și posibilitatea unei sesiuni minime cu două familii eligibile în timpul fiecărei zile. Acest control elimină imposibilități evidente; nu este o dovadă generală de fezabilitate.

Dacă prevalidarea identifică o contradicție, rezultatul este `infeasible` cu motive concrete: de exemplu „Sunt necesare 3 zile, dar numai 2 au suficient timp pentru o sesiune minimă”. Nu se adaugă echipament și nu se elimină excluderi automat. Sugestiile de corectare sunt afișate separat și cer modificarea explicită a profilului.

Dacă algoritmul epuizează bugetul fără o soluție validă, rezultatul este `no_feasible_found`, fără afirmația că problema este imposibilă. Anularea și erorile tehnice sunt stări distincte. Nu se salvează un plan invalid ca recomandare.

## 7. Scor și explicabilitate

Formula și algoritmii sunt definiți exact în [algorithms.md](algorithms.md). Toate componentele sunt normalizate în [0,1]. Ponderile sunt finite, nenegative, cu sumă 1; o sumă diferită cu mai mult de 1e−9 este respinsă, nu normalizată în secret. Scorul valid este în [0,100].

Interfața arată valoarea fiecărei componente, ponderea, contribuția la total, timpul utilizat, volumul pe grupe, deficitele și avertismentele. Configurația și versiunile datelor/scorului rămân asociate rezultatului. Un scor ridicat înseamnă potrivire cu modelul proiectului, nu eficacitate medicală demonstrată.

## 8. Salvare și progres

Un rezultat nou este temporar până la apăsarea „Salvează programul”; rularea și metricele ei sunt totuși persistate pentru istoric. Programele salvate sunt snapshot-uri: numele, prescripțiile, catalogul și profilul folosit rămân reproductibile când profilul/catalogul curent se schimbă.

Jurnalul unei sesiuni poate referi un program salvat sau o sesiune liberă. Înregistrează data locală, durată reală, itemi efectuați, serii, repetări sau secunde, încărcare opțională 0–500 kg, efort perceput 1–10, masă corporală opțională și observații de maximum 1.000 caractere. Valorile negative, nefinite și datele viitoare sunt respinse. Corectarea și ștergerea intră în funcționalitatea de bază.

Graficul greutății folosește numai zile cu măsurare; nu inventează puncte. Aderența se calculează pentru un program selectat și o săptămână calendaristică luni–duminică: sesiuni planificate distincte bifate / frecvența programului, plafonată la 100%. Implicit se selectează programul activ și săptămâna curentă; fără program selectat se afișează „indisponibil”. Două înregistrări pentru aceeași zi planificată în aceeași săptămână nu dublează aderența. Schimbarea programului activ nu rescrie intrările și rezultatele istorice ale altui program. Stocarea timpilor este UTC, iar datele jurnalului folosesc fusul IANA ales în cont, implicit Europe/Chisinau.

Ștergerea unui plan păstrează jurnalul efectiv, dar elimină legătura către plan; etichetele exercițiilor efectuate rămân snapshot-uri. Ștergerea profilului cere confirmare și șterge profilul, planurile, rulările, experimentele private și progresul; contul rămâne și cere un profil nou. Ștergerea contului elimină și sesiunile de autentificare. Scenariile sintetice comune nu conțin date personale.

## 9. Criterii de acceptare a versiunii 1

| ID | Rezultat verificabil |
| --- | --- |
| AC01 | Utilizatorul se înregistrează, se autentifică și poate accesa numai propriile date |
| AC02 | Profilul poate fi creat, modificat și șters; toate conflictele de intrare au mesaje în română |
| AC03 | Fiecare mediu are catalog eligibil și poate produce cel puțin un plan valid pe un scenariu demonstrativ |
| AC04 | SA, TS și ACO sunt implementate de la zero, independent, cu aceeași evaluare și același format |
| AC05 | Planurile returnate respectă toate restricțiile, inclusiv timpul încălzirii și setul de echipament |
| AC06 | Scorul recalculat din plan coincide cu scorul rezultatului și contribuțiile afișate însumează totalul |
| AC07 | Același seed și aceeași configurație produc același plan/scor/istoric numeric, excluzând timp și memorie |
| AC08 | Comparația rapidă include toate cele trei rezultate și identifică numai cel mai bun rezultat valid al rulării |
| AC09 | Benchmarkul are 30 de seed-uri/scenariu/algoritm, buget comun, fișiere brute și grafice generate din acestea |
| AC10 | Salvarea/exportul/importul intern JSON păstrează planul; progresul apare din înregistrări reale |
| AC11 | Cererile neautorizate, CSRF și accesul la datele altui cont sunt testate |
| AC12 | Instalarea de la zero, migrarea, seed-ul idempotent și pornirea sunt verificate pe Python 3.12 |
| AC13 | Toate testele obligatorii din TASKS.md sunt executate, iar eșecurile și limitările sunt raportate |
| AC14 | Media lipsă este marcată explicit; textele de alimentație și risc respectă limitele definite |

Nu este necesar ca un algoritm să câștige toate scenariile. Este necesar ca rezultatele și explicațiile să provină din rulări reale.
