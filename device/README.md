# GetFit pe dispozitiv

Aplicație în română pentru Windows x64 și Android 8+, cu planuri de 8 săptămâni, jurnal, recomandări explicite și alimentație. Aceleași fișiere HTML/CSS/JS rulează în Electron pe Windows și în Android System WebView pe telefon. Nu există server HTTP în aplicație și nu se instalează Python pe telefon.

Designul aprobat și regulile de păstrare sunt în [DESIGN.md](DESIGN.md). Antetul rămâne orizontal, cu temă luminoasă/întunecată și calendarul păstrat. Actualizarea 1.1.0 adaugă fotografii în același stil editorial pe toate paginile, în paleta aprobată. Versiunea 1.1.1 introduce logoul 06, monograma GF în pictograme și intro-ul de 2 secunde.

## Ce conține

- Versiunea 1.2.0: 47 de exerciții cu animații locale repetate, fără sunet, în catalog, program și formularul de antrenament. Redarea respectă mișcarea redusă și se oprește la închiderea detaliilor sau ieșirea din ecran. Au fost retrase 27 de exerciții fără un clip corespunzător; programele și jurnalele vechi rămân lizibile. Asocierile, proveniența și motivele retragerii sunt în [media/README.md](media/README.md).
- Maximum 4 profiluri locale, fiecare cu PIN de 6 cifre; schimbarea profilului blochează sesiunea precedentă. Datele sunt criptate AES-GCM, cheia fiind derivată din PIN cu PBKDF2-SHA256, 310.000 iterații. Numele profilului rămâne vizibil pe ecranul de alegere.
- Trei programe diferite cu același obiectiv și orar. Algoritmii și validările din `getfit/` se execută în Python WebAssembly, într-un worker; nu sunt înlocuite cu rezultate predefinite. Măsurarea RSS/tracemalloc se omite în această versiune, fără a schimba căutarea.
- Jurnal pe serii, repetări/secunde, greutate externă și dificultate; greutate corporală opțională. Feedback săptămânal. Ajustările au nevoie de dovezi repetate și se aplică numai după acceptare, în săptămâni viitoare. Se păstrează prescripțiile originale și versiunile anterioare.
- 78 de rețete și fotografii din `Retete_fitness.docx`. Ingrediente și preparare complete. Trei propuneri de meniu, fiecare cu 7 zile × 3 mese. Alegerea unui meniu îl salvează, iar fiecare înlocuire păstrează o copie a meniului anterior.
- Preferințe alimentare: obiectiv, general/vegan/fără lactoză, termeni de ingrediente excluse, reper caloric opțional. Programul ales determină zilele de antrenament; prânzul preferă preparate mai consistente în acele zile. Nu se estimează calorii arse sau necesar personal din numele exercițiilor. Fiecare preparat folosește o porție din document; totalul real și diferența față de reper sunt afișate. Nu sunt inventate valori pentru proteine, grăsimi sau carbohidrați.
- Temă luminoasă implicită, designul anterior păstrat, buton de noapte imediat după GetFit, tranziții pentru navigare și săptămâni; respectă `prefers-reduced-motion`.
- Export/import criptat `.getfit`; importul creează un profil separat și respectă limita de 4. Nu există sincronizare automată între dispozitive. PIN-ul vechilor copii nu se schimbă când este schimbat PIN-ul curent. Nu există recuperare online a PIN-ului.

PIN-ul are entropie limitată; criptarea și temporizarea încercărilor nu înlocuiesc blocarea sistemului de operare pentru protejarea unui dispozitiv pierdut. Sesiunea se blochează după 15 minute de inactivitate. Copiile trebuie păstrate periodic, separat de dispozitiv.

## Pictograme native

Android folosește pictograma adaptivă din `res/mipmap-anydpi-v26/ic_launcher.xml`, cu monograma GF bleu pe fundal antracit. Windows include `web/app.ico` în fereastră și în resursele PE ale `GetFit.exe`, în toate dimensiunile originale. `windows_icon.py` înlocuiește resursele în spațiul alocat, păstrează structura executabilului și nu prezintă o semnătură de editor pentru binarul modificat. Instalatorul aplică aceeași pictogramă după verificarea runtime-ului oficial. Nu rămâne sigla implicită Electron.

Versiunea 1.0.2 păstrează identitatea aplicației, originea IndexedDB și cheia Android a construirii precedente, pentru a permite actualizarea cu păstrarea datelor.

## Navigarea pe telefon și tema

Butonul „Meniu” deschide un panou din dreapta. Pagina rămâne pe loc, cu fundal întunecat ușor și blur. Panoul are animații de intrare/ieșire și se închide prin X, alegerea opțiunii, atingerea fundalului, Escape sau Back pe Android. Preferința de mișcare redusă elimină animațiile. Desktopul păstrează navigarea în antet.

Pictogramele soare/lună cu stele reprezintă tema activă; sunt SVG, fără emoji. Barele Android de sus/jos sunt închise (`#101422`) cu simboluri albe în ambele teme. Fundalul rădăcinii și setările de contrast țin cont și de comportamentul edge-to-edge din Android 15.

## Repararea cache-ului pe Windows

Windows 1.0.3 oprește complet pornirea unei a doua instanțe înainte de inițializarea Chromium. Pentru aplicația offline, cache-ul HTTP pe disc și cache-ul shaderelor GPU sunt dezactivate prin comutatoare Electron/Chromium aplicate înainte de `whenReady`. Locațiile `userData` și `sessionData`, IndexedDB și profilurile nu se schimbă; accelerarea grafică rămâne disponibilă.

Pentru o instalare existentă nu este necesară descărcarea completă. `python device/tools/build_windows_repair.py` generează în workspace scriptul mic `repara_cache_getfit.py` și copia `.txt`. Pune-l în folderul aplicației sau în folderul părinte, închide GetFit și rulează:

```powershell
python .\repara_cache_getfit.py
```

Poți indica precis folderul executabilului cu `--app "E:\cale\GetFit-Windows"`. Scriptul verifică identitatea aplicației, păstrează copii ale fișierelor de pornire, înlocuiește mai întâi dependența nouă și revine la sursele inițiale dacă înlocuirea e refuzată. Nu accesează sau șterge datele profilurilor ori vechea bază SQLite. După reparare, deschide `GetFit.exe`.

Teste pentru pornirea Windows: `node --test device/tests/windows-startup.test.cjs`. Android rămâne la 1.0.2; această corecție se aplică Windows.

## Construire

Din rădăcina proiectului, cu acces Internet pentru runtime-uri:

```bash
python device/tools/prepare.py
python device/tools/package.py --windows --android
python device/tools/build_installer.py
```

`prepare.py` verifică integritatea npm SHA-512 a Pyodide 314.0.8 și SHA-256 al pachetelor Pydantic. `package.py` verifică runtime-ul Electron 42.0.0 cu lista oficială SHA-256 și SDK-ul Android cu metadatele HTTPS oficiale. Activele finale sunt inventariate SHA-256. Cache-ul și cheia de semnare rămân în `.getfit-build` în afara checkout-ului; nu se comit în Git.

Android se construiește pe Linux cu Java JDK (compiler module), SDK 35 și build-tools 35.0.0. Cheia locală de instalare este creată la prima construire. Păstrează privat keystore-ul pentru actualizări compatibile; variabilele `GETFIT_KEYSTORE` și `GETFIT_KEYSTORE_PASSWORD` permit cheia proprie. Pachetul nu este publicat în Play Store și nu are permisiunea INTERNET. Un Android System WebView actualizat este necesar pentru WebAssembly, module workers, WebCrypto și IndexedDB.

Rezultate în `dist/device/`: `GetFit-Windows.zip`, folderul cu `GetFit.exe`, `GetFit-Android.apk`, `SHA256SUMS.txt`, activele `web/`. Windows nu are încă semnătură comercială de editor. Android are semnătură APK v2/v3 de construire locală. Nu se publică nimic automat.

Pentru reimportarea documentului sursă:

```bash
python device/tools/prepare.py --recipes /cale/Retete_fitness.docx
```

## Instalare când descărcarea ZIP nu merge

`build_installer.py` generează în workspace `instaleaza_getfit_aplicatie.py` și copia `.txt`, pentru deschidere/copiere din interfața chatului. Pe Windows, pune documentul `Retete_fitness.docx` lângă script și rulează:

```powershell
python .\instaleaza_getfit_aplicatie.py
```

Este suficient Python 3.12+ pentru instalator; nu instalează pachete pip. Prima pregătire descarcă runtime-urile oficiale, verifică fotografiile din document, reconstruiește exact APK-ul deja semnat și verifică hash-ul complet. Cheia de semnare nu este inclusă. Deschide apoi `GetFit-Windows/GetFit.exe`; copiază APK-ul rezultat pe telefon și instalează-l. Utilizarea aplicațiilor este offline după această pregătire.

Instalatorul creează un folder nou, nu înlocuiește versiunea Python/web și nu modifică `var/getfit.db`. Opțiuni: `--recipes "cale.docx"`, `--output "folder-nou"`, `--no-start`, `--prepare-only` (active și APK, fără runtime Windows).

Pentru distribuția compactă 1.2.0 (aproximativ 8 MB), constructorul poate folosi videoclipurile originale:

```bash
python device/tools/build_installer.py --local-videos /cale/clipuri-originale --embed-photos
```

Acest mod include fotografiile rețetelor și posterele exercițiilor. La instalare, utilizatorul alege dosarul cu MP4-urile originale, extrase din arhivă; sunt căutate inclusiv subdosarele. Fișierele sunt identificate prin SHA-256, chiar dacă au fost redenumite. Instalatorul reconstruiește exact cele 47 de videoclipuri livrate din mostrele originale și antetele incluse, fără FFmpeg, pachete pip sau document Word pe calculatorul utilizatorului. Originalele sunt doar citite. Prima pregătire descarcă în continuare runtime-urile oficiale. Opțiunea `--videos "calea-dosarului"` permite indicarea directă a surselor, fără selector.

## Transfer din baza veche

```powershell
python device\tools\export_legacy.py "E:\cale\GetFit-instalat\var\getfit.db" "profiluri-vechi.json"
```

În aplicație: „Importă din versiunea veche”, alege exportul, e-mailul contului și un PIN nou. Exportul folosește o copie SQLite consistentă, inclusiv WAL, deschisă numai pentru citire; nu exportă parole sau sesiuni. Jurnalele fără detalii pe exerciții se păstrează distinct, fără a inventa serii. Exportul intermediar JSON este necriptat și rămâne local.

## Verificare

```bash
python device/tools/prepare.py
.venv/bin/python -m pytest -q
.venv/bin/ruff check getfit scripts migrations tests device
.venv/bin/ruff format --check getfit scripts migrations tests device
node --test device/tests/nutrition.test.mjs
```

Testul de browser livrează activele din memorie la aceeași origine HTTPS folosită de Android, cu rețeaua dezactivată. El verifică motorul WebAssembly real, jurnalul, rețetele, PIN-ul, persistența, criptarea și copiile. Acest test nu înlocuiește proba APK-ului pe telefon sau a executabilului pe Windows; mediul de construire este Linux.

## Fotografiile interfeței — 1.1.0

Toate paginile folosesc același sistem vizual: panou fotografic cu gradient bleumarin, titluri albe și accente bleu, cu o versiune discretă a fotografiei în fundal. Formularele, cardurile și rețetele rămân lizibile în ambele teme. Cele patru imagini originale sunt incluse local ca WebP (aproximativ 580 KB în total), fără acces Internet la utilizare. Vezi `web/visuals/provenance.json` și `DESIGN.md`. Windows și Android sunt la 1.1.0; identitatea aplicației, originile de stocare, formatul datelor și cheia existentă Android se păstrează pentru actualizare.

## Logo și pornire — 1.1.1

Logo-ul ales este varianta 06: GetFit cu litere înclinate și accent bleu, plus monograma GF pentru pictograme. Antetul și subsolul folosesc contururi vectoriale, fără dependență de fonturi. Geometria este în `design/logo06/geometry.json`; `python device/tools/render_brand.py` sincronizează SVG, HTML și Android, iar `python device/tools/render_icons.py` exportă PNG/ICO.

Intro-ul se execută o singură dată la deschiderea ferestrei: GF se formează, apare numele, apoi estompare către profiluri/PIN, aproximativ 2 secunde în total. Tema salvată se aplică înainte de primul cadru. Mișcarea redusă elimină animația și scurtează așteptarea. Interfața nu rămâne blocată dacă încărcarea eșuează. Schimbarea paginilor sau a profilului nu repetă intro-ul.

Windows și Android sunt la 1.1.1 (Android cod 5), cu identitatea și stocarea profilurilor păstrate. Verificări: `pytest tests/test_device_startup.py tests/test_device_icons.py tests/test_device_appearance.py tests/test_device_browser.py tests/test_device_transfer.py`.
