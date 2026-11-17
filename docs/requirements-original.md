Vreau să dezvolți împreună cu mine, etapizat, un proiect de an pentru disciplina „Analiza și proiectarea algoritmilor”. Citește integral acest context și tratează-l drept specificația de bază a proiectului. Nu mă obliga să repet informațiile deja incluse aici.

## Date generale

Denumirea proiectului:

„GetFit – aplicație pentru optimizarea și generarea programelor personalizate de antrenament”

Domeniul proiectului:

Sisteme informatice pentru fitness, generarea programelor personalizate de antrenament și optimizare multicriterială.

Echipa:

1. Martînov Maxim, TI-251;
2. Volcanova Sabina, TI-251;
3. Nichifor Valeria, TI-251.

Limbajul principal de programare: Python.

Proiectul trebuie să fie suficient de complex pentru o echipă de trei studenți și să evidențieze în primul rând componenta algoritmică, nu doar interfața.

## Ideea proiectului

GetFit este o aplicație care generează programe săptămânale de antrenament adaptate profilului utilizatorului.

Aplicația trebuie să țină cont de:

- obiectivul utilizatorului;
- nivelul de pregătire;
- vârsta;
- sexul;
- masa corporală;
- statura;
- numărul de zile disponibile;
- durata disponibilă pentru fiecare antrenament;
- frecvența antrenamentelor;
- mediul de antrenament;
- echipamentul disponibil;
- grupele musculare prioritare;
- exercițiile preferate;
- exercițiile excluse;
- eventualele limitări declarate de utilizator.

Mediile de pregătire acceptate trebuie să includă:

- sală de forță;
- domiciliu cu echipament minim;
- domiciliu fără echipament.

Rezultatul principal trebuie să fie un program săptămânal care conține:

- zilele de antrenament;
- exercițiile din fiecare zi;
- ordinea exercițiilor;
- numărul de serii;
- numărul de repetări sau durata;
- pauzele orientative;
- durata estimată a sesiunii;
- grupele musculare solicitate;
- exerciții de încălzire corespunzătoare.

## Algoritmii proiectului

Trebuie implementați de la zero următorii trei algoritmi:

1. Simulated Annealing;
2. Tabu Search;
3. Ant Colony Optimization.

Nu utiliza biblioteci care implementează direct acești algoritmi. Pot fi utilizate biblioteci generale precum NumPy, Pandas și Matplotlib, dar logica celor trei algoritmi trebuie implementată în proiect.

Algoritmii trebuie să funcționeze independent. Ei nu formează un algoritm hibrid și nu își transmit soluțiile unul altuia.

Fiecare algoritm trebuie:

- să primească același profil de utilizator;
- să utilizeze aceeași bază de exerciții;
- să respecte aceleași restricții;
- să utilizeze aceeași funcție obiectiv;
- să genereze propria variantă de program;
- să returneze rezultatul într-un format comun;
- să raporteze timpul de execuție, memoria utilizată și evoluția scorului.

Aplicația trebuie să permită:

- executarea unui singur algoritm;
- executarea tuturor algoritmilor pe aceleași date;
- compararea rezultatelor;
- afișarea programului cu cel mai bun scor.

## Rolul corect al algoritmilor

### Simulated Annealing

Algoritmul trebuie să pornească de la un program inițial și să îl modifice progresiv.

Operațiile de vecinătate pot include:

- adăugarea unui exercițiu;
- eliminarea unui exercițiu;
- înlocuirea unui exercițiu;
- mutarea unui exercițiu în altă zi;
- interschimbarea a două exerciții;
- modificarea numărului de serii;
- modificarea numărului de repetări;
- schimbarea ordinii exercițiilor.

Algoritmul trebuie să accepte întotdeauna soluțiile mai bune și să poată accepta probabilistic unele soluții mai slabe, în funcție de temperatura curentă.

Trebuie configurate:

- temperatura inițială;
- temperatura minimă;
- rata de răcire;
- numărul maxim de iterații;
- sămânța generatorului aleator.

### Tabu Search

Algoritmul trebuie să genereze și să evalueze mai multe soluții vecine ale programului curent.

Lista tabu trebuie să memoreze temporar mișcările recente, cum ar fi:

- mutarea unui exercițiu;
- înlocuirea unui exercițiu;
- interschimbarea exercițiilor;
- modificarea unei zile.

Lista tabu nu este utilizată pentru stocarea profilului utilizatorului. Profilul este păstrat în baza de date.

Algoritmul trebuie să includă:

- lungimea configurabilă a listei tabu;
- criteriu de aspirație;
- dimensiunea configurabilă a vecinătății;
- numărul maxim de iterații;
- numărul maxim de iterații fără îmbunătățire;
- sămânța generatorului aleator.

O mișcare tabu trebuie să poată fi acceptată dacă produce cea mai bună soluție găsită până în acel moment.

### Ant Colony Optimization

Algoritmul trebuie să utilizeze mai multe furnici artificiale, iar fiecare furnică trebuie să construiască independent un program săptămânal.

Alegerea unui exercițiu trebuie să depindă de:

- cantitatea de feromon;
- compatibilitatea exercițiului cu obiectivul;
- nivelul utilizatorului;
- echipamentul disponibil;
- grupa musculară;
- timpul rămas;
- exercițiile deja selectate;
- necesitatea recuperării.

Algoritmul trebuie să includă:

- numărul de furnici;
- numărul de iterații;
- influența feromonului;
- influența informației euristice;
- rata de evaporare;
- cantitatea de feromon depusă;
- sămânța generatorului aleator.

Soluțiile mai bune trebuie să depună mai mult feromon. Evaporarea trebuie să reducă influența alegerilor vechi și să prevină convergența prematură.

Colaborarea dintre furnicile din interiorul ACO nu înseamnă colaborarea dintre cei trei algoritmi principali.

## Modelarea problemei

O soluție trebuie reprezentată printr-un program săptămânal comun tuturor algoritmilor.

Definește modele clare pentru:

- profilul utilizatorului;
- exercițiu;
- zi de antrenament;
- element al antrenamentului;
- program săptămânal;
- configurația algoritmului;
- rezultatul optimizării;
- componentele scorului;
- rezultatul unui experiment.

Separă restricțiile în două categorii.

### Restricții obligatorii

Un program invalid trebuie respins sau reparat dacă:

- folosește echipament indisponibil;
- conține un exercițiu exclus;
- depășește timpul disponibil;
- nu respectă numărul de zile;
- conține exerciții incompatibile cu mediul ales;
- depășește limitele stabilite pentru volumul unei sesiuni;
- conține duplicate nejustificate;
- lasă o zi fără conținut valid.

### Criterii de optimizare

Funcția obiectiv trebuie să evalueze:

- concordanța cu obiectivul utilizatorului;
- echilibrul dintre grupele musculare;
- distribuția volumului;
- varietatea exercițiilor;
- respectarea preferințelor;
- utilizarea eficientă a timpului;
- recuperarea dintre sesiuni;
- adecvarea la nivelul utilizatorului;
- numărul și gravitatea încălcărilor.

Folosește o funcție obiectiv multicriterială comună:

score(plan) =
    w_goal × goal_match
  + w_balance × muscle_balance
  + w_variety × exercise_variety
  + w_time × time_utilization
  + w_recovery × recovery_quality
  + w_preference × preference_match
  - penalty × constraint_violations

Nu utiliza o singură valoare opacă. Returnează și componentele scorului, pentru ca utilizatorul și raportul să poată explica de ce un program este considerat mai bun.

Ponderile trebuie să fie configurabile și validate.

## Compararea algoritmilor

Comparația trebuie să fie corectă și reproductibilă.

Toți algoritmii trebuie testați:

- pe aceleași profiluri;
- pe aceeași bază de exerciții;
- cu aceeași funcție obiectiv;
- cu aceleași restricții;
- cu semințe aleatoare controlate;
- cu un buget comparabil de evaluări sau timp.

Nu compara doar o singură rulare. Pentru fiecare scenariu, execută fiecare algoritm de mai multe ori, de exemplu 20–30 de rulări.

Colectează:

- cel mai bun scor;
- scorul mediu;
- scorul median;
- abaterea standard;
- timpul de execuție;
- memoria utilizată;
- numărul evaluărilor funcției obiectiv;
- numărul restricțiilor încălcate;
- evoluția celui mai bun scor;
- stabilitatea între rulări.

Generează:

- tabele comparative;
- grafice de convergență;
- grafice pentru timpul de execuție;
- grafice pentru consumul de memorie;
- grafice pentru distribuția scorurilor;
- concluzii bazate pe rezultate.

Nu declara un algoritm „cel mai bun” doar după o singură execuție.

## Funcționalitățile aplicației

Aplicația trebuie să includă cel puțin:

1. Înregistrarea și autentificarea utilizatorului;
2. Crearea profilului;
3. Actualizarea și ștergerea profilului;
4. Introducerea obiectivului și preferințelor;
5. Selectarea mediului și echipamentului;
6. Selectarea frecvenței și duratei antrenamentelor;
7. Generarea programului cu un algoritm ales;
8. Executarea tuturor algoritmilor în modul de comparație;
9. Vizualizarea programului pe zile;
10. Vizualizarea scorului și a componentelor sale;
11. Compararea algoritmilor prin tabele și grafice;
12. Salvarea programelor generate;
13. Înregistrarea progresului utilizatorului;
14. Vizualizarea istoricului progresului;
15. Afișarea exercițiilor de încălzire;
16. Afișarea materialelor demonstrative foto sau video;
17. Afișarea unor sugestii generale privind alimentația.

Sugestiile alimentare trebuie să fie generale și educative. Nu formula diete medicale, diagnostice sau tratamente.

Dacă utilizatorul declară boli cronice, factori de risc sau limitări serioase, aplicația trebuie să afișeze un avertisment și să recomande consultarea unui medic sau antrenor calificat. Aplicația nu trebuie prezentată drept înlocuitor pentru un specialist.

## Tehnologii implicite

Dacă proiectul este gol și nu există o arhitectură stabilită, utilizează implicit:

- Python 3.12;
- FastAPI pentru backend;
- Jinja2, HTML, CSS și JavaScript simplu pentru interfață;
- Bootstrap doar dacă simplifică interfața;
- SQLAlchemy pentru accesul la date;
- SQLite pentru dezvoltare;
- Pydantic pentru validarea datelor;
- Alembic pentru migrarea bazei de date;
- Pandas pentru agregarea rezultatelor;
- Matplotlib sau Plotly pentru grafice;
- psutil și tracemalloc pentru măsurarea memoriei;
- pytest pentru testare.

Dacă în repository există deja alte tehnologii, inspectează-le înainte de a lua o decizie și păstrează-le dacă sunt potrivite.

Interfața aplicației și documentația destinată utilizatorului trebuie să fie în limba română. Identificatorii din cod pot fi în limba engleză.

## Modelul de date

Proiectează cel puțin următoarele entități:

- User;
- UserProfile;
- Equipment;
- Exercise;
- ExerciseMuscleGroup;
- WorkoutPlan;
- WorkoutDay;
- WorkoutItem;
- AlgorithmConfiguration;
- AlgorithmRun;
- BenchmarkScenario;
- ProgressEntry.

Exercițiul trebuie să poată conține:

- denumire;
- descriere;
- grupa musculară principală;
- grupe musculare secundare;
- nivel;
- echipament;
- mediu;
- tip;
- durată estimată;
- interval orientativ de serii;
- interval orientativ de repetări;
- imagine;
- material video;
- restricții sau observații.

Pentru început, creează un set de date demonstrativ, coerent și ușor de extins. Nu utiliza linkuri sau informații inventate prezentate drept surse reale. Pentru media lipsă, folosește placeholder-e explicite.

## Arhitectura codului

Separă clar:

- modelele domeniului;
- baza de date;
- funcția obiectiv;
- validarea restricțiilor;
- generarea și repararea soluțiilor;
- implementarea fiecărui algoritm;
- serviciul de generare a programelor;
- serviciul de benchmark;
- rutele aplicației;
- interfața;
- graficele;
- testele.

Creează o interfață comună, de exemplu:

Optimizer.optimize(problem, config, seed) -> OptimizationResult

Implementează separat:

- SimulatedAnnealingOptimizer;
- TabuSearchOptimizer;
- AntColonyOptimizer.

OptimizationResult trebuie să conțină cel puțin:

- best_plan;
- best_score;
- score_components;
- execution_time;
- peak_memory;
- objective_evaluations;
- convergence_history;
- seed;
- algorithm_name;
- configuration.

Nu duplica funcția obiectiv în fiecare algoritm.

## Calitatea codului

Respectă următoarele reguli:

- folosește type hints;
- folosește dataclasses sau modele Pydantic unde este potrivit;
- separă responsabilitățile;
- evită fișierele foarte mari;
- evită valorile magice;
- păstrează parametrii algoritmilor în configurații;
- validează toate datele de intrare;
- tratează erorile explicit;
- adaugă docstring-uri funcțiilor importante;
- scrie comentarii numai unde logica nu este evidentă;
- nu introduce cod neutilizat;
- nu simula funcționalități declarate drept finalizate;
- nu ascunde erorile prin valori implicite arbitrare.

## Testarea obligatorie

Scrie teste pentru:

- calculul funcției obiectiv;
- validarea restricțiilor;
- generarea soluției inițiale;
- operatorii de vecinătate;
- mecanismul de reparare;
- Simulated Annealing;
- lista tabu și criteriul de aspirație;
- actualizarea și evaporarea feromonilor;
- reproductibilitatea prin seed;
- serializarea programului;
- serviciul de benchmark;
- rutele principale ale aplicației.

Verifică prin teste că:

- algoritmii nu modifică profilul utilizatorului;
- programele rezultate respectă restricțiile obligatorii;
- același seed produce rezultate reproductibile;
- rezultatele celor trei algoritmi au același format;
- graficele sunt construite din date reale;
- comparația nu amestecă rulări cu configurații incompatibile.

După fiecare etapă, rulează testele relevante și raportează exact rezultatele. Nu afirma că testele au trecut dacă nu au fost executate.

## Fișiere și documentație

Creează și menține:

- README.md;
- docs/project-specification.md;
- docs/architecture.md;
- docs/algorithms.md;
- docs/benchmark-methodology.md;
- TASKS.md;
- CHANGELOG.md;
- fișier de configurare a proiectului;
- script pentru inițializarea bazei de date;
- script pentru rularea benchmarkurilor;
- teste automate.

README trebuie să explice:

- scopul proiectului;
- instalarea;
- configurarea;
- inițializarea bazei de date;
- pornirea aplicației;
- rularea testelor;
- rularea benchmarkurilor;
- structura directoarelor.

TASKS.md trebuie actualizat după fiecare etapă, astfel încât un chat Codex nou să poată continua lucrul fără pierderea contextului.

## Etapele de dezvoltare

Dezvoltă proiectul incremental.

### Etapa 1 – Analiza repository-ului

- Citește AGENTS.md, dacă există;
- Analizează toate fișierele existente;
- Identifică tehnologiile și modificările nesalvate;
- Nu șterge și nu suprascrie lucrul existent;
- Prezintă arhitectura găsită și problemele observate.

### Etapa 2 – Specificația tehnică

- Creează specificația domeniului;
- Definește modelul datelor;
- Definește restricțiile;
- Definește funcția obiectiv;
- Definește interfața comună a algoritmilor;
- Definește metodologia comparației.

### Etapa 3 – Nucleul algoritmic

- Implementează modelele domeniului;
- Implementează funcția obiectiv;
- Implementează validarea;
- Implementează generarea soluției inițiale;
- Implementează operatorii de vecinătate;
- Implementează repararea soluțiilor;
- Adaugă testele corespunzătoare.

### Etapa 4 – Algoritmii

- Implementează Simulated Annealing;
- Implementează Tabu Search;
- Implementează Ant Colony Optimization;
- Testează fiecare algoritm separat;
- Verifică formatul comun al rezultatelor.

### Etapa 5 – Benchmarkul

- Creează scenarii de test;
- Rulează experimente repetate;
- Salvează rezultatele;
- Generează tabele și grafice;
- Compară algoritmii corect.

### Etapa 6 – Aplicația

- Implementează baza de date;
- Implementează autentificarea;
- Implementează profilurile;
- Implementează generarea planurilor;
- Implementează interfața;
- Implementează progresul utilizatorului;
- Integrează modulul de comparație.

### Etapa 7 – Verificarea finală

- Rulează toate testele;
- Verifică instalarea de la zero;
- Verifică funcționalitățile principale;
- Elimină placeholder-ele nejustificate;
- Actualizează documentația;
- Prezintă ce este finalizat și ce mai lipsește.

## Modul de colaborare cu mine

La începutul fiecărei sesiuni:

1. Inspectează repository-ul și fișierele de context;
2. Citește README.md, TASKS.md și documentele relevante;
3. Verifică starea Git;
4. Spune-mi concis ce este deja realizat;
5. Propune următorul pas concret;