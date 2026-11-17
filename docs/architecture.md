# Arhitectura GetFit

Stare: arhitectura țintă a versiunii complete. Prototipul v0.1 este implementat și folosește modulele `domain.py`, `catalog.py`, `optimization/`, `db.py`, `web/`, `templates/`, `static/` și serviciile de generare/benchmark. Structura efectivă și comenzile sunt în README.md.

Diferențe deliberate ale demonstrației: profilurile, rezultatele și programele sunt snapshot-uri JSON validate în tabele SQLAlchemy, cu migrare Alembic; schema relațională detaliată de mai jos rămâne țintă. Rutele HTML sunt implementate, iar API-ul JSON are momentan citirea rezultatelor rulării. Generarea folosește un worker separat și afișează așteptarea, fără progres procentual fictiv; joburile persistente/anularea nu sunt încă livrate. Jurnalul este simplu, fără itemi/încărcări individuale. Pentru lista exactă de funcții terminate și restante, vezi TASKS.md.

## 1. Tehnologii și structură

Python 3.12, FastAPI, Uvicorn, Jinja2, HTML/CSS/JavaScript simplu, SQLAlchemy 2, SQLite, Alembic, Pydantic 2, NumPy/Pandas, Matplotlib, psutil, tracemalloc, pytest și httpx. Argon2id pentru parole, prin `argon2-cffi`. Se folosesc versiuni compatibile fixate într-un lockfile la implementare; acest document nu inventează un lockfile netestat. Nu sunt permise biblioteci care implementează SA, TS sau ACO.

Graficele sunt generate server-side cu Matplotlib și servite ca PNG; datele brute au export JSON/CSV. Alegerea evită dependența de CDN. Interfața folosește CSS local, fără Bootstrap dacă nu este necesar. Sistemul funcționează fără Internet după instalare, cu excepția deschiderii voluntare a linkurilor media externe.

```text
getfit/
  main.py                     # app factory și lifespan
  config.py                   # setări, fără secrete în cod
  domain/                     # dataclasses înghețate, enum-uri, snapshot-uri
  optimization/
    constraints.py            # validator unic
    objective.py              # funcție obiectiv unică
    construction.py           # constructor comun
    neighborhood.py           # operatori și semnături
    repair.py                 # reparare limitată
    budget.py                 # contor de evaluări și anulare
    base.py                   # Protocol Optimizer
    simulated_annealing.py
    tabu_search.py
    ant_colony.py
  db/
    session.py
    models/                   # modele ORM, fără logică algoritmică
    repositories/             # acces la date filtrat după proprietar
  schemas/                    # Pydantic: formulare, API, exporturi
  services/
    auth.py
    profiles.py
    catalog.py
    generation.py
    benchmarks.py
    progress.py
    jobs.py
  web/
    routes/
    templates/
    static/css/
    static/js/
  reporting/                  # agregare și grafice din rezultate reale
  data/                       # catalog și scenarii sintetice versionate
scripts/
  init_db.py                  # migrare + seed explicit și idempotent
  run_benchmarks.py
migrations/
tests/
  unit/
  integration/
  acceptance/
docs/
var/                          # ignorat Git: DB, exporturi, joburi
pyproject.toml
uv.lock
.env.example
```

Manager de dependențe propus: `uv`, cu `uv sync --frozen` după crearea lockfile-ului. Pachetul trebuie instalabil și prin Python standard din metadatele proiectului, dar calea documentată/testată va fi una singură. Domeniul/optimizarea nu importă FastAPI, SQLAlchemy sau rutele. Rutele validează și apelează servicii; serviciile coordonează persistența și optimizarea. Catalogul este imuabil în timpul unei rulări.

## 2. Modele de domeniu

| Model | Conținut obligatoriu |
| --- | --- |
| `UserProfile` | date validate, zile/bugete, frecvență, obiectiv, nivel, echipament, preferințe, excluderi, priorități, limitări |
| `Exercise` | ID și familie, nume/instrucțiuni, medii, echipament, grupe/coeficienți, dificultate, opțiuni de prescripție, timpi și media |
| `WorkoutItem` | ID exercițiu, opțiune, ordine și snapshot descriptiv |
| `WorkoutDay` | zi săptămână, buget secunde, încălzire, itemi, durată calculată |
| `WorkoutPlan` | zile, versiune schemă, amprentă problemă, data generării |
| `ScoreComponents` | G/M/D/Y/U/R/F/L, ponderi, contribuții, total, încălcări |
| `AlgorithmConfiguration` | nume, parametri specifici validați, buget, seed, versiune |
| `OptimizationResult` | contractul complet din algorithms.md, fără obiecte ORM |
| `ExperimentResult` | rulări brute, scenariu/amprente, metadate mediu, agregate și fișiere |

Exportul canonic este JSON UTF-8, `schema_version=1`, chei sortate pentru amprentare, enum-uri ca șiruri stabile, timp în secunde și UTC ISO-8601. NaN/Infinity sunt interzise. La citire se validează versiunea; versiunile necunoscute sunt respinse explicit. Hash-ul rezultatului reproductibil exclude ID-uri DB, timestamp, timp de execuție și memorie.

## 3. Model relațional

ID-urile sunt UUID text, în afară de cheile compuse din tabelele de asociere. Timestamps UTC. Foreign keys sunt active în SQLite. Câmpurile JSON au schemă Pydantic și versiune; nu înlocuiesc relațiile principale ale planului.

| Entitate | Câmpuri și relații |
| --- | --- |
| `User` | id, normalized_email UNIQUE, password_hash, timezone, created_at, updated_at |
| `AuthSession` | id, user_id FK, token_hash UNIQUE, csrf_token_hash, created_at, expires_at; revocare prin ștergere |
| `UserProfile` | id, user_id FK UNIQUE, age, sex nullable, weight_kg, height_cm, goal, level, frequency, environment, risk_flag, limitation_notes, revision |
| `ProfileAvailability` | profile_id, weekday: UNIQUE împreună; duration_seconds |
| `Equipment` | id stabil, code UNIQUE, name_ro, description |
| `ProfileEquipment` | profile_id, equipment_id: PK compus |
| `MuscleGroup` | id stabil, code UNIQUE, name_ro |
| `ProfilePriority` | profile_id, muscle_group_id: PK compus |
| `Limitation` | code PK, name_ro, description |
| `ProfileLimitation` | profile_id, limitation_code: PK compus |
| `Exercise` | id stabil, family_id, name_ro, description, instructions, difficulty, type, compound, seconds_per_rep, setup_seconds, per_side, image_path nullable, video_url nullable, provenance, license nullable, catalog_version, active |
| `ExerciseMuscleGroup` | exercise_id, muscle_group_id: PK compus; role primary/secondary, coefficient; exact o grupă primară |
| `ExerciseEquipment` | exercise_id, equipment_id: PK compus; toate cerute simultan |
| `ExerciseEnvironment` | exercise_id, environment: PK compus |
| `ExerciseLimitation` | exercise_id, limitation_code: PK compus; compatibility allowed/forbidden/unknown |
| `ExercisePrescription` | id stabil, exercise_id, sets, repetitions nullable, duration_seconds nullable, rest_seconds, goal_affinities JSON; CHECK exact unul dintre repetări/durată |
| `ProfileExercisePreference` | profile_id, exercise_id: PK compus; kind preferred/excluded |
| `AlgorithmConfiguration` | id, user_id nullable pentru preseturi, algorithm, parameters JSON, weights JSON, evaluation_budget, version |
| `OptimizationJob` | id, user_id, kind generate/compare/benchmark, status, progress, cancel_requested, started_at, finished_at, error_code nullable |
| `AlgorithmRun` | id, job_id, user_id, configuration_id, algorithm, seed, problem_snapshot JSON, problem_fingerprint, configuration_snapshot JSON, status, stop_reason, score nullable, components JSON, violations JSON, evaluations, duration_seconds, peak_python_bytes, rss_baseline_bytes, peak_rss_bytes, history JSON, result_snapshot JSON, run_order |
| `WorkoutPlan` | id, user_id, run_id, name, saved_at, is_active, profile_revision, profile_snapshot JSON, catalog_hash, score_version, schema_version |
| `WorkoutDay` | id, plan_id, weekday, budget_seconds, estimated_seconds; UNIQUE(plan_id,weekday) |
| `WorkoutItem` | id, day_id, exercise_id nullable, phase warmup/main, position, prescription_snapshot JSON, exercise_snapshot JSON; UNIQUE(day_id,phase,position) |
| `BenchmarkScenario` | id, user_id nullable pentru scenarii comune, code, version, profile_snapshot JSON, expected_feasibility, catalog_hash |
| `BenchmarkExperiment` | id, user_id nullable pentru CLI, scenario_id, seeds JSON, budget, score_version, configs JSON, metadata JSON, status, created_at |
| `BenchmarkExperimentRun` | experiment_id, run_id: PK compus; UNIQUE(experiment_id,algorithm,seed) prin validare/tranzacție de serviciu |
| `ProgressEntry` | id, user_id, plan_id nullable, workout_day_id nullable, performed_on, duration_seconds, body_weight_kg nullable, perceived_effort nullable, notes |
| `ProgressItem` | id, entry_id, exercise_id nullable, exercise_snapshot JSON, order, completed_sets JSON cu reps/seconds/load_kg |

Un utilizator are un profil, multe planuri, rulări și intrări de progres. Un plan are mai multe zile, o zi mai mulți itemi. O rulare poate genera cel mult un plan salvat. Profilele, planurile și rezultatele sunt întotdeauna izolate prin `user_id`.

Catalogul utilizat anterior se dezactivează sau se păstrează versionat, nu se șterge în cascadă din istoricul utilizatorului. Snapshot-urile păstrează informația chiar când FK este `NULL`. Un singur plan activ/utilizator este impus prin index unic parțial. Ștergerile respectă politica explicită din project-specification.md; migrarea și testele verifică efectele cascadei.

## 4. Contract HTTP

Interfața HTML și API-ul apelează aceleași servicii. Formularele folosesc POST și redirect 303 după succes. Rutele API au prefix `/api/v1`; JSON de eroare: `error.code`, `error.message` în română, `error.fields`, `request_id`, fără stack trace sau date personale.

| Rută API | Comportament |
| --- | --- |
| `POST /auth/register`, `/auth/login`, `/auth/logout` | cont și sesiune |
| `POST /auth/change-password` | parola veche + nouă, revocă celelalte sesiuni |
| `GET, PUT, DELETE /profile` | profilul contului curent; PUT complet cu revision pentru conflicte |
| `GET /exercises`, `/exercises/{id}` | paginare/filtere și detalii |
| `POST /generations` | profil salvat + algoritm/config/seed; răspuns 202 cu job_id |
| `POST /comparisons` | trei rulări independente, același snapshot și buget; 202 |
| `GET /jobs/{id}`, `POST /jobs/{id}/cancel` | stare/progres real și anulare cooperantă |
| `GET /runs/{id}` | rezultat inclusiv scor/istoric; numai proprietarul |
| `POST /plans` | salvează rezultatul valid al unei rulări proprii |
| `GET /plans`, `/plans/{id}` | istoric și detalii |
| `DELETE /plans/{id}`, `POST /plans/{id}/activate` | ștergere/activare |
| `GET /plans/{id}/export?format=json|csv` | fișier din snapshot |
| `GET, POST /progress` | listă și intrare nouă |
| `GET, PATCH, DELETE /progress/{id}` | citire/corectare/ștergere |
| `POST /benchmarks`, `GET /benchmarks/{id}` | pornire și raport |
| `GET /benchmarks/{id}/export?format=json|csv` | rezultate brute + manifest |
| `DELETE /account` | confirmare și parolă, elimină datele contului |
| `GET /health/live`, `/health/ready` | proces viu / DB accesibilă, migrații și catalog valide |

Coduri: 400 cerere imposibil de interpretat, 401 sesiune absentă/expirată, 403 CSRF, 404 resursă absentă sau a altui cont, 409 conflict de revision/job activ, 422 validare/profil contradictoriu, 429 rată depășită, 500 eroare internă. `no_feasible_found` este rezultat de optimizare, nu eroare HTTP 500.

Paginile HTML: `/`, `/register`, `/login`, `/dashboard`, `/profile`, `/exercises`, `/generate`, `/jobs/{id}`, `/plans`, `/plans/{id}`, `/compare`, `/progress`, `/benchmarks`, `/benchmarks/{id}`, `/nutrition`, `/settings`. Navigarea și erorile sunt în română. Tabelele au descrieri accesibile, formularele au etichete și tastatură, iar graficele au tabel de date alternativ. Layout utilizabil la lățimi de 360 px și desktop.

## 5. Joburi și execuție

Optimizarea CPU nu rulează în event loop. Un manager local FIFO lansează un singur proces de calcul simultan; comparațiile/benchmarkurile rulează secvențial pentru măsurători corecte. Workerul primește numai snapshot-uri serializabile și nu moștenește sesiuni SQLAlchemy. Părintele persistă progresul/rezultatul în tranzacții scurte, maximum o actualizare UI/secundă; istoricul complet vine la final.

La pornire, joburile `running` rămase după o întrerupere devin `interrupted`, cu posibilitatea unei relansări noi. Nu sunt marcate drept finalizate. Anularea este verificată între evaluări/construcții; după timeout de grație se termină doar workerul propriu și se marchează `cancelled`. Un job păstrează rezultatele deja terminate ale comparației, dar afișează clar comparație incompletă.

Limite inițiale: un job activ/cont, 10.000 evaluări la generare interactivă, maximum 30 seed-uri și 6 scenarii din UI, timeout de siguranță 120 s/rulare interactivă și 300 s/rulare benchmark. Aceste timeout-uri previn blocarea; o rulare oprită astfel nu este echivalentă cu una care și-a consumat bugetul. CLI poate primi limite explicite mai mari, înregistrate în manifest. Nu se lansează automat benchmarkul complet la pornirea aplicației.

SQLite folosește WAL, foreign_keys=ON și busy_timeout=5000; nu se folosește pe mai multe mașini concurente. O eroare DB este raportată, nu înlocuită cu succes fictiv.

## 6. Autentificare și protejarea datelor

Parole: 12–128 caractere, fără tăiere silențioasă; Argon2id cu parametrii bibliotecii verificate pe mediul țintă și salvați în hash. E-mail normalizat prin trim + lowercase, validat și unic. Token de sesiune opac, 32 octeți aleatori criptografic; numai hash-ul se stochează. Durată absolută 12 ore, sesiune nouă după login, invalidare la logout/schimbare de parolă.

Cookie: HttpOnly, SameSite=Lax, Path=/; Secure activ în HTTPS, opțiune locală explicită pentru HTTP. Token CSRF legat de sesiune pentru toate operațiile de modificare autentificate și pre-sesiune pentru formularele de autentificare. Fără CORS cross-origin implicit. Jinja autoescape; descrierile/notele sunt text, nu HTML executabil. Interogările sunt parametrizate prin SQLAlchemy.

Login: maximum 5 încercări/minut pe pereche IP/e-mail normalizat și limită globală/IP; registrul local trebuie să aibă expirare și teste. Nu se loghează parole, tokenuri, profiluri medicale sau corpuri întregi de formulare. Nu se includ secrete în Git. Autorizarea se verifică la fiecare operație și la exporturi, nu doar prin ascunderea butoanelor.

Configurație propusă: `GETFIT_DATABASE_URL` (implicit DB sub var), `GETFIT_COOKIE_SECURE`, `GETFIT_LOG_LEVEL`, `GETFIT_MAX_WORKERS=1`, `GETFIT_DATA_DIR`. Tokenurile sunt generate la runtime; funcționarea locală nu necesită o cheie API. Backup-ul SQLite se face prin API-ul de backup, cu acces limitat la utilizatorul local, și nu se adaugă în Git. O instanță publică necesită separat HTTPS, politici de retenție și o revizuire a operării; acestea nu sunt declarate implementate de această specificație.

## 7. Instalare și verificare planificate

După implementare, README va conține comenzile efectiv testate pentru: instalarea Python/dependențe cu lockfile, `alembic upgrade head`, seed idempotent, pornire Uvicorn, testare și benchmark. Nu se execută migrarea/seed-ul implicit la importul unui modul sau în fiecare request.

Inițializarea refuză să suprascrie exerciții modificate cu aceeași versiune/hash diferit. Adăugarea unei versiuni noi este tranzacțională. Reexecutarea nu dublează date și nu șterge conturi. Testele folosesc baze temporare și nu ating `var/getfit.db`.

Sunt necesare verificări pe trei niveluri: unitare pentru domeniu/algoritmi, integrare pentru DB/API/autorizare și acceptanță pentru fluxul cont→profil→generare→salvare→progres→comparație. Serverul trebuie pornit și verificat prin cereri funcționale reale; un port deschis nu validează aplicația.
