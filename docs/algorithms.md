# Modelul matematic și algoritmii GetFit

Stare: SA, TS, ACO și nucleul comun sunt implementate în prototipul v0.1. Acest document păstrează proiectarea versiunii complete; starea verificată este în TASKS.md.

Precizări pentru v0.1: adecvarea la obiectiv este o euristică explicită versionată în `goal_affinity`, în funcție de tipul exercițiului și echipament, nu încă o etichetă separată pentru fiecare prescripție. Feromonii zilelor și ai itemilor sunt implementați. Se măsoară peak Python cu tracemalloc și snapshot-uri RSS inițial/final; peak RSS și anularea cooperativă rămân pentru etapa următoare. Istoricul numeric conține evaluarea, scorul curent, cel mai bun valid și încălcările; timestamp pe fiecare punct nu este încă înregistrat. Configurația comună actuală este definită și validată în `AlgorithmConfig`.

## 1. Reprezentare și contract comun

`OptimizationProblem` este un snapshot imuabil al profilului, catalogului eligibil, regulilor, ponderilor, versiunilor și amprentelor SHA-256 calculate din JSON canonic. Planul este o listă de zile indexate 0–6, fiecare cu încălzire și itemi ordonați. Itemul referă o opțiune discretă `(exercise_id, sets, repetitions | seconds, rest_seconds)`.

`Optimizer.optimize(problem, config, seed) -> OptimizationResult` este interfața unică. Fiecare apel are propriul `random.Random(seed)` și construiește propria soluție. Nu citește rezultatele celorlalți algoritmi și nu modifică profilul sau catalogul. Colecțiile din care se extrage aleator sunt sortate stabil; nu se folosește `hash()` Python pentru seed-uri.

Rezultatul are `status`, `best_plan` opțional, `best_score` opțional, `score_components`, `violations`, `execution_time_seconds`, `peak_python_bytes`, `rss_baseline_bytes`, `peak_rss_bytes`, `objective_evaluations`, `convergence_history`, `seed`, `algorithm_name`, `configuration`, `problem_fingerprint`, `stop_reason`, `error` opțional. Un plan/scor lipsește dacă nu s-a găsit o soluție validă. Statusuri: `completed`, `infeasible`, `no_feasible_found`, `cancelled`, `failed`.

Fiecare punct al convergenței conține numărul evaluării, scorul valid curent dacă există, cel mai bun scor valid de până atunci sau `null`, încălcările candidatului și timpul scurs. Se înregistrează după fiecare evaluare; graficul principal folosește evaluări pe axa X. Scorul curent poate scădea; cel mai bun scor valid nu scade.

## 2. Volum și ținte comune

Fiecare exercițiu principal are un coeficient de 1 pentru grupa primară și coeficienți secundari 0–0,5. Încălzirea este exclusă din volum. Volumul efectiv săptămânal pentru grupa m este `v_m = Σ sets_i × coefficient(i,m)`. Pentru timpul fiecărei sesiuni se folosește formula din specificația domeniului.

Țintele demonstrative de volum sunt derivate numai din aceleași date pentru toate algoritmii:

- `A = Σ` cele mai mari `frequency` bugete zilnice, în minute.
- `P = max(0, A − 5 × frequency)` reprezintă minutele rămase după încălzire.
- Densități euristice în serii efective/minut: forță 0,30; hipertrofie 0,40; condiție generală 0,45; controlul greutății 0,45.
- `T = min(P × density × level_factor, frequency × session_set_cap × 1.5)`, cu `level_factor` 0,8/1,0/1,1. Factorul 1,5 este un plafon de proiect pentru volumul efectiv, incluzând grupele secundare.
- Prioritate brută `r_m = 2` pentru grupele prioritare, altfel 1; `q_m = r_m / Σ r` și `target_m = T × q_m`.

Țintele nu sunt prescripții fiziologice validate. Sunt constante comune, versionate, pentru compararea unor euristici. Nu se schimbă după programul ales de un algoritm; alegerea unor zile mai scurte nu reduce ținta pentru a îmbunătăți artificial scorul. Echipamentul insuficient poate duce la deficite de volum explicate utilizatorului.

## 3. Componente normalizate

Se notează `clip(x) = min(1, max(0,x))`, `V = Σ v_m`, iar n este numărul itemilor principali. Toate sumele au ordine deterministă și folosesc precizie float64. Cazurile cu plan gol sau zile lipsă sunt invalide și primesc componente zero acolo unde numitorul ar fi zero.

| Componentă | Definiție |
| --- | --- |
| `goal_match` G | media adecvării prescripțiilor la obiectiv, ponderată cu numărul de serii; etichete explicite în catalog |
| `muscle_balance` M | `clip(1 − 0.5 × Σ_m abs(v_m/V − q_m))`; dacă V=0, M=0 |
| `volume_match` D | `1 − mean_m(clip(abs(v_m−target_m)/max(target_m,1)))` |
| `exercise_variety` Y | număr familii de mișcare distincte în săptămână / n; dacă n=0, Y=0 |
| `time_utilization` U | media pe zilele de antrenament a `min(session_seconds/budget_seconds,1)` |
| `recovery_quality` R | formula ciclică de mai jos |
| `preference_match` F | preferințe eligibile prezente / preferințe eligibile, plafonat la 1; fără preferințe eligibile, F=1 |
| `level_match` L | media ponderată cu serii a `1 − abs(user_level−exercise_level)/2`, cu niveluri 1–3 |

Preferințele neeligibile sunt enumerate separat cu motive și nu intră în numitor. Scorul de preferințe nu recompensează repetarea aceluiași exercițiu. Favorizarea nivelului mai apropiat este o regulă de proiect; exercițiile mai ușoare rămân eligibile și adesea necesare.

Pentru recuperare se calculează volumul zilnic `v_(d,m)`. O grupă este solicitată semnificativ dacă `v_(d,m) ≥ 2`. Pentru fiecare grupă cu cel puțin două zile semnificative, zilele sunt sortate ciclic și se calculează intervalele în ore `h = 24 × ((d_next−d) mod 7)`, inclusiv ultima→prima. Costul unei perechi este `max(0,(48−h)/48)`. R este `1 − media costurilor tuturor perechilor`; fără perechi, R=1. Este o aproximare pe zile, fără ore exacte sau promisiuni despre recuperarea individuală.

Separarea D și L extinde explicit formula de bază din cerințe pentru a nu ascunde distribuția volumului și adecvarea nivelului în alte componente.

Ponderi implicite, în ordinea G/M/D/Y/U/R/F/L: **0,20 / 0,15 / 0,15 / 0,10 / 0,10 / 0,15 / 0,10 / 0,05**. `weighted_quality = 100 × Σ w_c × c`. Configurația respinge NaN, infinit, valori negative, componente necunoscute și sumă diferită de 1 ±1e−9.

## 4. Încălcări și scor invalid

Validatorul întoarce încălcări structurate `(code, day, item, severity, actual, limit)`, ordonate stabil. O eroare atomică se numără o dată; echipamentele lipsă ale aceluiași item sunt o singură eroare cu lista lor. Pentru depășire de timp, volumul excesiv și numărul greșit de zile, severitatea este `max(1, excess/max(limit,1))`; pentru celelalte erori este 1. Se raportează atât numărul erorilor, cât și suma severităților H.

`score(plan) = weighted_quality − 1000 × H`.

Astfel, orice invalid are scor ≤−900, iar orice valid are scor ≥0. Restricțiile obligatorii nu pot fi compensate prin preferințe. Optimizatorii pot folosi scorul invalid pentru explorare după o reparare nereușită, dar `best_plan` este actualizat exclusiv cu soluții valide. La egalitate se folosește ordinea canonică a JSON-ului planului; pentru aspirație este necesară îmbunătățire strictă.

Exemplu de verificare manuală a agregării: G=0,8; M=0,9; D=0,75; Y=0,6; U=0,9; R=1; F=0,5; L=1 → scor valid **80,75**. Cu o încălcare de severitate 1 → **−919,25**. Acest exemplu nu este rezultat de benchmark.

## 5. Construcție inițială, vecinătate și reparare

Constructorul comun primește problema și RNG-ul propriu apelului. Selectează exact frecvența de zile dintre cele disponibile, favorizând intervalele de recuperare; umple întâi două familii eligibile/zi, apoi adaugă opțiuni discrete până când timpul/volumul nu mai permit. Se folosesc deficitul de volum și potrivirea cu obiectivul pentru ponderi pozitive de selecție. Se încearcă maximum 100 de construcții; epuizarea nu dovedește imposibilitatea. Fiecare plan complet propus este evaluat și consumă buget.

Operatori, cu selecție uniformă dintre cei aplicabili: adaugă, elimină (păstrând minimum două), înlocuiește, mută între zile, schimbă doi itemi, modifică serii, modifică repetări/durată, reordonează în aceeași categorie și mută o sesiune pe o zi disponibilă liberă. Operațiile copiază planul, nu mută obiectele sursă. Schimbarea unei prescripții folosește numai opțiunile permise. Operațiile fără schimbare nu consumă evaluare; se caută altă operație până la limita de încercări.

Repararea comună, limitată la 50 de modificări:

1. Înlătură referințe inexistente, incompatibilități și duplicate pe familie.
2. Restabilește numărul și apartenența zilelor, folosind zilele eligibile disponibile.
3. Alege prescripții permise și reface ordinea canonică și încălzirea.
4. Reduce seriile/opțiunile care depășesc timpul sau volumul, apoi elimină itemi cu contribuție marginală mică, fără a coborî sub două familii.
5. Completează zilele insuficiente cu opțiuni eligibile care încap; dacă nu reușește, întoarce explicit invalid și diagnostice.

Repararea folosește deficite și metadate, fără apeluri ascunse la funcția obiectiv. Evaluarea completă se face o dată după reparare. Nu se relaxează profilul și nu se schimbă configurația. După reparare, mișcarea tabu se deduce din diferența efectivă a planurilor, nu numai din operația intenționată.

## 6. Simulated Annealing

Implicite: `initial_temperature=20`, `min_temperature=0.05`, `cooling_rate=0.995`, `max_iterations=5000`. Validări: T0>Tmin>0, 0<rată<1, iterații pozitive. Bugetul comun de evaluări și seed-ul sunt obligatorii.

Se construiește soluția inițială. La fiecare iterație se propune un vecin, se repară și se evaluează. Pentru `delta = candidate_score − current_score`, se acceptă dacă delta≥0; altfel dacă `rng.random() < exp(delta/T)`. Se actualizează separat cel mai bun plan valid. După fiecare iterație `T = T × cooling_rate`.

Oprire la buget, iterații, temperatură minimă, anulare ori imposibilitatea de a produce o mișcare diferită după 50 de încercări. Pragul de temperatură și iterațiile se configurează suficient de larg în benchmark pentru a permite bugetul comun. SA nu primește inițializarea TS sau rezultatul ACO.

## 7. Tabu Search

Implicite: `tabu_tenure=15` iterații, `neighborhood_size=30`, `max_iterations=2000`, `max_stagnant_iterations=100`. Toate sunt întregi pozitive. „Lungimea listei” din UI este durata de interdicție; numărul efectiv de intrări poate varia cu mișcările compuse.

Se generează vecini până la dimensiunea configurată sau bugetul rămas. Toți vecinii generați, inclusiv cei ulterior declarați tabu și duplicatele, consumă evaluări. Se alege cel mai bun vecin admisibil, chiar dacă este mai slab decât soluția curentă. Ordinea canonică rezolvă egalitățile.

Un atribut de stare tabu este `(weekday, movement_family_id, canonical_prescription | ABSENT)`. Pentru fiecare familie/zi modificată, după acceptare se interzice restaurarea stării vechi până la `iteration + tabu_tenure + 1`, exclusiv. Astfel, pentru tenure=1 este interzisă exact iterația următoare. `ABSENT` permite blocarea și a inversului unei adăugări: eliminarea imediată a familiei nou introduse. Pentru reordonare, atributul este perechea ordonată de familii din aceeași zi; se interzice restaurarea relației vechi. Semnăturile se derivă din diferența reală după reparare, inclusiv pentru mișcări compuse.

Aspirația permite un vecin tabu **valid** dacă scorul lui depășește strict cel mai bun scor valid global; dacă nu există încă un valid, primul valid îndeplinește aspirația. Dacă toți vecinii sunt tabu, se înaintează contorul iterației pentru expirare; nu se încalcă interdicția în tăcere. Oprire la buget, stagnare, iterații, anulare sau lipsă de mișcări. Se testează separat expirarea și aspirația.

## 8. Ant Colony Optimization

Implicite: `ants=20`, `iterations=100`, `alpha=1`, `beta=2`, `evaporation_rate=0.2`, `deposit_q=1`, `initial_pheromone=1`, `pheromone_min=0.01`, `pheromone_max=10`. Furnici/iterații pozitive; α≥0, β>0, 0<ρ<1, Q>0, 0<τmin≤τ0≤τmax. Validările resping valori nefinite.

Feromonul are două tabele sparse: zile `tau_day[d]` și alegeri `tau_item[(d,slot,option_id)]`; `option_id` include exercițiul și prescripția, slot este poziția 0–7. Cheile lipsă au valoarea inițială ajustată cu evaporarea acumulată, nu se resetează la τ0 la fiecare acces. Implementarea poate materializa toate opțiunile eligibile pentru a simplifica această regulă.

Fiecare furnică alege zile distincte, apoi construiește succesiv itemii. Alegerile eligibile respectă echipamentul, limitările, nivelul, familiile deja alese, timpul și volumul rămase. Încercările de construcție sunt limitate; o furnică blocată finalizează candidatul parțial, îl repară și îl trimite evaluatorului chiar dacă rămâne invalid, consumând o evaluare. Nu reia nelimitat construcția în afara bugetului. Euristica zilei este `epsilon + 0.5×time_capacity + 0.5×recovery_spacing`, cu ambii termeni normalizați în [0,1]. `time_capacity` este bugetul zilei/maximul bugetelor; `recovery_spacing` este distanța ciclică minimă față de zilele deja alese împărțită la 3 și plafonată la 1; fără zile alese este 1.

Euristica unui item este `eta = epsilon + 0.25×goal + 0.25×deficit + 0.15×level + 0.15×fit + 0.10×novelty + 0.10×recovery`, unde epsilon=1e−6. Termenii sunt în [0,1]:

- goal = adecvarea prescripției din catalog;
- deficit = media deficitelor relative pozitive ale grupelor implicate, ponderată cu coeficienții exercițiului;
- level = termenul de nivel L pentru acest exercițiu;
- fit = 1−abs(timp_item/timp_rămas−0,5), plafonat în [0,1]; se include tranziția când este necesară;
- novelty = 1 dacă familia nu apare încă în săptămână, altfel 0;
- recovery = 1−maximum al costului de recuperare față de zilele deja construite pentru grupele implicate; fără conflict este 1.

Probabilitate `p(choice) = tau(choice)^alpha × eta(choice)^beta / Σ tau^alpha×eta^beta`, calculată cu scalare numerică pentru a evita overflow. Nu se apelează funcția obiectiv pentru fiecare alegere parțială. Se oprește umplerea unei zile după atingerea a 85% din buget sau când nu mai încape o opțiune eligibilă, păstrând minimum două familii; apoi se repară și se evaluează planul complet.

La finalul unei colonii: `tau = clip_to_bounds((1−rho)×tau + Σ deposits)`. Pentru fiecare furnică validă, pe cheile utilizate se adaugă `Q × (0.01 + score/100)`; invalidele nu depun. Depunerea crește strict cu scorul. Se evaporă toate cheile, inclusiv cele nealese. Nu se folosește un plan SA/TS ca elită. O colonie finală incompletă se actualizează numai cu furnicile efectiv evaluate.

## 9. Buget, performanță și teste algoritmice

O evaluare înseamnă un apel complet la validator și evaluator după construcție/reparare. Include soluția inițială și candidații invalizi; duplicatele evaluate se numără. Nu există cache de scor în experimentele de bază. Se oprește înainte de evaluarea B+1. Construcțiile parțiale ACO nu consumă evaluări, dar costul lor intră în timp/memorie.

Pentru K itemi, M=8 grupe și cel mult 6 zile, validarea și scorul sunt O(K+M×7). Cu B evaluări, SA și TS au evaluare O(B×K), plus generare/reparare; TS păstrează cel mult o vecinătate și lista tabu. ACO adaugă costul scanării opțiunilor la construcție: aproximativ O(B×K×C), C fiind opțiunile eligibile pe slot. Spațiul feromonilor este O(7×8×C), istoricul O(B). Acestea sunt limite pentru implementarea propusă, de verificat pe codul final.

Teste obligatorii: componente pe cazuri calculate manual; invalid sub orice valid; timpi unilaterali și ultima pauză; recuperare duminică–luni; inițializare și reparare terminate; lipsa mutării datelor sursă; probabilitatea SA cu RNG controlat; TS tabu/aspirație/expirare inclusiv după reparare; ACO normalizarea probabilităților/evaporare/depunere; buget exact; seed identic; serializare identică și format comun. Un test de seed nu compară timpii sau memoria.
