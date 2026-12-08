# Versiunea pentru navigator — ghid de compatibilitate

Acest ghid descrie varianta FastAPI și SQLite. Aplicația distribuită pentru Windows și Android este documentată în [ghidul de instalare](INSTALL.md).

# GetFit

Programe personalizate de antrenament, în română, cu trei variante la alegere, un ciclu de 8 săptămâni și jurnal pe exerciții.

## Aplicația locală Windows și Android

Noua aplicație este în `device/`: maximum 4 profiluri cu PIN, funcționare offline fără server, alimentație din 78 de rețete, temă de noapte și animații. Instrucțiunile de construire, instalare și transfer al datelor sunt în [device/README.md](../device/README.md). Versiunea web de mai jos este păstrată pentru compatibilitate și pentru istoricul SQLite.

## Pornire pe Windows — versiunea web existentă

1. Instalează Python **3.12**, cu opțiunea de adăugare în PATH.
2. Extrage proiectul într-un folder și deschide **porneste.bat**. Prima instalare necesită Internet.
3. Păstrează fereastra serverului deschisă. Browserul se deschide după ce aplicația este pregătită.
4. Creează un cont, completează profilul și generează cele trei programe.

Datele sunt în `var/getfit.db`. La actualizare, oprește serverul și păstrează acest fișier, inclusiv o copie de rezervă. Înlocuiește sursele și pornește din nou: migrarea adaugă tabelele noi fără să șteargă utilizatori, profiluri, planuri sau jurnalul vechi. Arhiva de distribuție nu conține o bază de date sau conturi precreate.

Launcherul păstrează în `var/venv_backup_*` un mediu Python incompatibil sau cu importuri defecte și creează unul nou. Nu modifică baza de date în această operație.

## Utilizare

- Profil: obiectiv, nivel, disponibilitate, echipament, preferințe și limitări. Greutatea corporală este opțională.
- Generare: trei combinații diferite de exerciții pentru același obiectiv și aceleași zile. Dacă restricțiile nu permit trei combinații, aplicația cere revizuirea profilului.
- Alegere: un program curent, cu data de început și opt săptămâni de antrenamente. Orarul de bază se repetă; variantele și programele anterioare rămân păstrate.
- Jurnal: fiecare serie efectuată, repetări sau secunde, greutatea echipamentului, dificultatea 1–10, exerciții omise și observații. Greutatea corporală este o măsurătoare separată.
- Feedback săptămânal: satisfacție, volum, încadrare în timp și observații. Poate fi completat după primul antrenament din săptămâna respectivă.
- Ajustări: după cel puțin trei antrenamente înregistrate pe versiunea curentă, aplicația caută automat recomandări la salvarea jurnalului sau feedbackului. Utilizatorul poate solicita și o verificare separată. Pentru modificarea încărcării unui exercițiu sunt necesare cel puțin două observații ale lui. O alternativă pentru un exercițiu poate fi solicitată separat, înainte de acest prag.
- Acceptare: propunerea explică modificările. Planul se schimbă numai după acceptare, din următoarea săptămână neîncepută. Pentru un program care încă nu a început, înlocuirea poate fi aplicată din prima săptămână. Istoricul și versiunile vechi rămân păstrate.

Recomandările folosesc reguli explicite, nu învățare automată: dificultate medie de cel puțin 8/10 sugerează o reducere; cel mult 6/10 și seriile/repetările planificate îndeplinite permit un pas de progres. Pentru greutăți externe pozitive, ajustările orientative sunt −10% sau +2,5%; fără o greutate externă se caută o treaptă permisă de repetări/secunde sau serii, respectând timpul și restricțiile. Feedbackul de volum prea greu sau timp insuficient poate favoriza reducerea. Nu fiecare grup de trei antrenamente produce obligatoriu o schimbare. Observațiile libere se păstrează, dar nu sunt interpretate automat.

## Dezvoltare

```bash
UV_CACHE_DIR=/workspace/.uv-cache uv sync --frozen
.venv/bin/python -m scripts.init_db
.venv/bin/python -m scripts.start --no-browser
```

Comenzile se execută din rădăcina proiectului. Pe un sistem Linux obișnuit se poate folosi și `bash porneste.sh`. Aplicația ascultă implicit pe `127.0.0.1:8000`. `GETFIT_DATABASE_URL` permite o bază separată; `GETFIT_COOKIE_SECURE=true` se folosește în spatele HTTPS.

Verificări:

```bash
.venv/bin/python -m pytest -q
.venv/bin/ruff check getfit scripts migrations tests
.venv/bin/ruff format --check getfit scripts migrations tests
```

Testul de browser folosește Chromium instalat în sistem și o bază temporară. Testele nu folosesc baza utilizatorului. Schema actuală este `0002`; catalogul activ are 47 de exerciții; definițiile retrase sunt păstrate pentru istoricul vechi.

## Structură

- `getfit/consumer.py`: trei variante cu același orar și validarea înregistrărilor pe exerciții.
- `getfit/program_engine.py`: calendar, istoric, alternative și propuneri de ajustare.
- `getfit/web/programs.py`: programul ales, jurnal, feedback și acceptarea propunerilor.
- `getfit/templates/`, `getfit/static/`: interfață responsive, paletă `#A8DCE7`, `#101422`, `#FFFFFF`, `#272B3B`.
- `getfit/optimization/`: algoritmii interni și validarea restricțiilor.
- `migrations/versions/0002_consumer_programs.py`: migrare aditivă, cu păstrarea datelor existente.

SA, TS și ACO rămân în backend. Interfața obișnuită nu afișează numele lor, parametri, scoruri, măsurători de execuție sau curbe de căutare. Comanda tehnică `python -m scripts.run_benchmarks` și documentația inițială din `docs/` sunt păstrate separat pentru dezvoltare și analiză.

Engleza rămâne o etapă viitoare. Versiunea de dispozitiv pentru Android și Windows este documentată în `device/README.md`. Detaliile actualizării și acoperirea cerințelor sunt în `docs/consumer-release.md`.
