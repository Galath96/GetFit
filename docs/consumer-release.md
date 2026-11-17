# Cerințe acceptate și implementarea GetFit

Actualizare: 16 noiembrie 2026. Sursa de pornire este arhiva `GetFit-surse.zip` transmisă de utilizator.

| Cerință | Implementare |
| --- | --- |
| Varianta albă, paleta exactă | Header orizontal, hero bleu, carduri albe și card de jurnal închis; CSS responsive și meniu mobil. |
| Eliminarea APA din fluxul obișnuit | Pagini de generare/alegere fără nume de algoritmi, bugete, parametri, scoruri, timpi, memorie sau grafice de căutare. |
| Fără etichete Demo | Etichetele sunt eliminate din interfață și titlul launcherului. Identificatorii interni ai catalogului și comenzile vechi sunt păstrate pentru compatibilitate. |
| Trei programe pentru aceeași țintă și orar | Orarul este ales o singură dată; cele trei căutări folosesc zilele fixate. Se verifică unicitatea combinațiilor de exerciții și toate restricțiile. |
| Alegerea unei variante | Se salvează planul și se creează un program curent de opt săptămâni. Programele anterioare rămân accesibile. |
| Durată de aproximativ două luni | Opt intervale consecutive de șapte zile, începând la data aleasă, cu calendar pentru fiecare antrenament. Orarul de bază se repetă. |
| Date după fiecare antrenament | Serii individuale, repetări/secunde, kg pe serie când se folosește echipament, dificultate pe exercițiu, omisiuni și observații. |
| Greutate corporală opțională | Câmp separat în profil și jurnal. Este folosită în graficul măsurătorilor, nu confundată cu încărcarea exercițiului. |
| Feedback săptămânal | Satisfacție, volum, timp disponibil și comentarii. Înlocuirea unui exercițiu are o solicitare separată și o propunere explicită. |
| Ajustări explicate, cu acord | Minimum trei antrenamente pe versiunea curentă și două observații pe exercițiu pentru ajustări de performanță. Căutarea se face automat după salvarea jurnalului/feedbackului și poate fi solicitată separat. Propunerile pot fi acceptate sau refuzate. |
| Păstrarea istoricului | Versiuni imuabile și snapshot la fiecare sesiune; acceptarea creează o versiune nouă și schimbă numai săptămâni viitoare neîncepute. |
| Română acum, engleză ulterior | Interfața actualizată rămâne în română. |
| Mobil ulterior | Web responsive acum; fără aplicație nativă sau sincronizare inventată. |

## Reguli de adaptare

Nu se promite un rezultat fizic după o săptămână. Feedbackul verifică dacă planul este practic și potrivit; ciclul continuă timp de opt săptămâni.

Regulile sunt documentate în README. Propunerile nu învață automat din text liber, greutatea corporală nu declanșează singură schimbări, iar o sesiune generală din jurnalul vechi nu este atribuită retrospectiv unui exercițiu. Un program foarte restrictiv poate să nu permită trei combinații sau o alternativă pentru o anumită grupă; interfața explică situația fără a relaxa restricțiile.

O propunere devine inutilizabilă dacă versiunea, profilul sau dovezile relevante s-au schimbat, ori dacă perioada vizată a început. Nu se aplică prin simpla vizualizare sau înregistrare a unei sesiuni.

## Date și compatibilitate

Migrarea `0001 → 0002` adaugă programe, pointerul programului curent, versiuni, sesiuni detaliate, feedback și propuneri. Tabelele vechi nu sunt șterse. Ștergerea unui plan salvat păstrează programele începute din el și istoricul; ștergerea explicită a unei sesiuni din jurnal elimină și detaliile sale. Exporturile JSON/CSV mai vechi rămân disponibile prin rutele de compatibilitate.

Launcherul Windows necesită Python 3.12, verifică importurile și arhivează un mediu virtual defect înainte de refacere. Execuția nativă a fișierului BAT necesită Windows; verificările automate ale aplicației sunt executate în Linux/Python 3.12 și Chromium.

## Corecție de afișare — 17 noiembrie 2026

La actualizarea unei instalări vechi, browserul putea combina HTML-ul nou cu CSS-ul vechi păstrat în cache. Adresele resurselor includ acum o versiune calculată din conținut; serverul solicită revalidarea resurselor statice. Pentru o instalare făcută înainte de această corecție, Ctrl+F5 forțează recitirea fișierelor.
