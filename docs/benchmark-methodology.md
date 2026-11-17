# Metodologia experimentelor GetFit

Stare: protocol pentru experimentul final. Un lot smoke de 9 rulări a fost executat și este descris în demo-results.md. Experimentul final pe scenarii multiple nu este încă executat și nu există un algoritm declarat câștigător general.

CLI-ul actual implementează profilul implicit sau un profil JSON, procese separate, JSONL, manifest, agregare și patru grafice. Nu implementează încă toate scenariile S1–S6 ca preseturi, reluarea automată a lotului, fișiere separate convergence/failures sau eșantionarea peak RSS; snapshot-urile RSS inițial/final nu sunt prezentate ca peak. Protocolul de mai jos descrie ținta rămasă pentru livrarea finală.

## 1. Întrebări de cercetare

1. Ce calitate obține fiecare algoritm la același număr de evaluări complete?
2. Cât de repede converge și cât de stabil este între seed-uri?
3. Cum se schimbă rezultatele cu timpul disponibil, echipamentul și restricțiile?
4. Care este costul în timp și memorie, inclusiv construirea și repararea candidaților?

Unitatea experimentală este `(scenario_fingerprint, algorithm, config_hash, seed, evaluation_budget, score_version, catalog_hash, code_version)`. Nu se combină rulări cu unități incompatibile, chiar dacă numele scenariilor coincid.

## 2. Scenarii sintetice

Profilurile sunt sintetice, nu date ale unor persoane. Toate au vârstă 25, sex nespecificat, masă 75 kg, statură 175 cm și fără factori de risc; datele acestea nu influențează artificial scorul.

| Cod | Configurație |
| --- | --- |
| S1 | începător, condiție generală, fără echipament, luni/miercuri/vineri disponibile, frecvență 3, 30 min/zi, fără priorități |
| S2 | intermediar, hipertrofie, sală, luni/marți/joi/vineri disponibile, frecvență 4, 60 min/zi, priorități piept/spate |
| S3 | intermediar, forță, acasă minim, luni/marți/joi/sâmbătă disponibile, frecvență 3, 45 min/zi, prioritate lanț posterior |
| S4 | începător, controlul greutății, fără echipament, toate zilele disponibile, frecvență 4, 20 min/zi, fără sărituri/fără impact |
| S5 | avansat, hipertrofie, sală, toate zilele disponibile, frecvență 5, bugete luni–duminică 45/60/30/60/45/75/30 min, priorități umeri/cvadricepși |
| S6 | începător, condiție generală, fără echipament, luni–vineri disponibile, frecvență 5, 15 min/zi, fără sprijin pe încheieturi |

Sală = bodyweight, gantere, bancă, halteră, discuri, rack, cablu, bară tracțiuni. Acasă minim = bodyweight, gantere, bandă elastică. Fără echipament = bodyweight. Codurile exacte ale exercițiilor preferate și excluse se fixează în fișierele scenariilor după construirea catalogului; nu se aleg aleator în timpul rulării. S2 va avea 3 preferințe și 2 excluderi eligibile în catalog, S3 două preferințe și o excludere. Aceste scenarii nu sunt declarate complet executabile înainte de completarea ID-urilor și validarea lor.

Se adaugă teste de robustețe separate: frecvență mai mare decât disponibilitatea, toate exercițiile eligibile excluse, încălzire imposibilă, timp insuficient pentru două familii și catalog cu metadate lipsă. Ele testează diagnosticele; nu intră în clasamentul calității planurilor. S6 nu este presupus fezabil fără verificarea catalogului: dacă este contradictoriu, devine caz de robustețe, iar manifestul consemnează înlocuitorul fezabil înainte de experimentul final.

## 3. Buget și repetări

Experimentul principal: 30 seed-uri fixe, întregii 1000–1029, pentru fiecare algoritm și scenariu; buget **2.000 evaluări complete/rulare**. Cu șase scenarii fezabile sunt 540 rulări și maximum 1.080.000 evaluări. Ordinea algoritmilor se rotește pe seed, pentru a reduce influența ordinii/încălzirii mediului. Se rulează secvențial pe aceeași mașină, cu același catalog și aceleași ponderi.

Același seed permite refacerea experimentului; nu implică aceleași alegeri aleatoare în algoritmi diferiți. Fluxurile sunt locale și independente. Configurațiile și constantele se îngheață înainte de lotul final. Ajustarea pe rezultatele lotului final invalidează comparația și cere un lot nou, etichetat separat.

Parametri pentru lotul principal: SA folosește implicitele, dar `min_temperature=1e-6` și `max_iterations=100000`; TS folosește implicitele, dar `max_iterations=100000` și `max_stagnant_iterations=100000`; ACO are 20 furnici și 100 iterații. Constructorul și evaluările inițiale consumă același buget. Se permite o colonie/vecinătate finală incompletă; nu se depășește 2.000.

Opririle timpurii, lipsa unei soluții, erorile și timeout-urile sunt raportate cu bugetul efectiv; nu sunt completate artificial cu scoruri copiate pentru a pretinde un buget consumat. Tabelul principal de calitate la buget comun folosește numai rulările care au atins bugetul și au un plan valid. Raportul păstrează separat rezultatele tuturor rulărilor, rata de succes și motivele excluderii; nu ascunde selecția. Dacă ratele de eșec diferă, nu se declară un câștigător general numai din subsetul reușit.

Un experiment secundar cu buget de timp este opțional și separat, de exemplu 2 s/rulare după calibrare pe mașina reală. Nu se amestecă cu experimentul bazat pe evaluări și nu se pretinde reproductibilitate identică a planurilor sub oprire după ceas.

## 4. Măsurători

Fiecare rulare rulează într-un proces nou, după încărcarea și validarea problemei. Se capturează separat costul de încărcare și costul optimizării. Cronometrarea folosește `time.perf_counter_ns()` și include constructor, vecinătate, reparare, scor și actualizări interne; exclude pornirea procesului, DB, salvarea fișierelor, graficele și randarea HTML.

`tracemalloc.start()` se activează înainte de optimizare, cu adâncime fixă comună; se raportează maximul alocărilor Python în octeți. Părintele eșantionează RSS-ul procesului la 10 ms cu psutil; se păstrează baseline, peak absolut și `max(0,peak−baseline)`. Eșantionarea poate rata vârfuri scurte și nu este o măsurătoare exactă a fiecărei alocări. RSS și tracemalloc sunt metrici diferite și nu se adună.

Timpul măsurat include overhead-ul tracemalloc, activ identic pentru toate algoritmii; această limitare apare în raport. Pentru concluzii despre performanță fără instrumentare se poate executa un lot secundar separat, cu aceleași planuri/scoruri verificate prin amprentă. Nu se amestecă timpi instrumentați cu timpi neinstrumentați.

Metadate obligatorii: OS/kernel/arhitectură, CPU și număr nuclee disponibil, RAM disponibilă, Python și versiuni dependențe, versiune cod și existența modificărilor locale, versiune catalog/scor, configurații complete, seed, ordine, moment, limite și mod de măsurare. Procesul nu citește valori de mediu secrete pentru metadate.

## 5. Fișiere și agregare

Un director `var/benchmarks/<experiment_id>/` conține `manifest.json`, `runs.jsonl`, `summary.csv`, `convergence.csv`, `failures.csv` și `plots/`. JSONL păstrează fiecare rezultat complet sau referința către snapshot-ul său JSON; manifestul include hash-urile fișierelor și versiunile. Scrierile sunt atomice; reluarea nu dublează o unitate experimentală deja finalizată. Un experiment întrerupt este marcat incomplet.

Pentru fiecare scenariu/algoritm se raportează: număr planificat, finalizat, valid, eșuat, anulat, timeout; rata validă; scor maxim, mediu, median, deviație standard de eșantion (ddof=1), IQR; timp mediu/median; peak Python și RSS; evaluări; număr/severitate încălcări. Pentru subdouă scoruri valide, deviația standard este indisponibilă, nu zero.

Stabilitatea este descrisă prin deviație standard, IQR și rata de succes, fără un indice opac. Se raportează separat toate componentele scorului; se verifică dacă o îmbunătățire vine numai dintr-un criteriu cu pondere mare. Intervalele de încredere bootstrap 95% pentru media scorului pot fi incluse, cu seed și număr de resampling-uri fixe (10.000); ele nu substituie raportarea eșecurilor.

Grafice obligatorii: convergența mediană și banda percentilă 25–75 versus evaluări, distribuția scorului valid (boxplot + puncte), timp/algoritm și memorie/algoritm. Graficele sunt generate din fișierele lotului curent. Lipsa unui scor valid este lipsă de date, fără interpolare numerică din zero. Curbele pentru opriri timpurii sunt afișate separat; nu se extind tacit până la bugetul final.

Raportul nu compară direct mediile unor scenarii diferite fără a explica agregarea și păstrează întotdeauna tabelele pe scenariu. Un eventual clasament global folosește rangul mediu pe scenarii cu succes complet comparabil, cu ponderare egală și reguli de egalitate documentate. Nu se inventează semnificație statistică; testele statistice suplimentare sunt opționale și cer corecție pentru comparații multiple.

## 6. Verificări înainte de lotul final

1. Testele algoritmice și de buget sunt trecute; se validează toate scenariile și amprentele.
2. Se rulează un smoke benchmark: un scenariu, 3 seed-uri, 100 evaluări, toate algoritmii. Rezultatele smoke sunt etichetate separat.
3. Se verifică existența a 9 rulări distincte, componente corecte și grafice care folosesc datele lor.
4. Se calibrează costul unui scenariu înainte de alocarea lotului mare; se estimează durata din măsurători, nu se presupune.
5. După lot, se verifică cardinalitățile, exit code, seed-urile, unicitatea și fișierele; 0 teste/rulări nu înseamnă succes.
6. Concluziile finale răspund întrebărilor inițiale și menționează limitele catalogului, euristicilor și mașinii folosite.
