# Verificarea aplicației de dispozitiv

## 18 noiembrie 2026 — pornire Windows și cache blocat

- 4 teste Node verifică comutatoarele înainte de inițializarea sesiunii, păstrarea datelor și execuția punctului real `main.cjs` pentru instanța principală/secundară. Toate au trecut. Cele 3 teste Node de alimentație au trecut.
- 4 teste Python pentru reparare au trecut: descoperirea instalării, copie a surselor, aplicare repetată, păstrarea profilurilor și executabilului, revenire după `PermissionError` și rularea scriptului livrat într-o cale cu spații.
- Windows 1.0.3 include `startup.cjs` atât în pachet, cât și în instalator. Aplicația dezactivează cache-urile HTTP și shader GPU pe disc; nu schimbă `userData`/`sessionData` și nu mută IndexedDB. O a doua instanță nu mai continuă inițializarea după `app.quit()`.
- Scriptul mic de reparare este disponibil separat (~7 KB), cu copie de siguranță a fișierelor de pornire și fără reinstalare, Internet sau dependențe pip.
- Pachetul Windows și instalatorul complet au fost regenerate. APK-ul Android și activele interfeței nu se schimbă. Testarea nativă pe Windows rămâne de făcut pe dispozitiv; în cloud au fost verificate fluxul de pornire și repararea.

## 18 noiembrie 2026 — panou mobil, tema activă și barele Android

- `pytest -q`: **103 passed**, 0 failed, 0 skipped, 95,76 s. După alinierea finală a opțiunilor meniului, cele două teste de aspect mobil și reconstrucția APK au fost repetate: **3 passed**. Cele 3 teste Node de alimentație și verificările Ruff au trecut.
- „Meniu” nu mai are simbol hamburger. Opțiunile apar într-un dialog modal ancorat la dreapta, cu animații de intrare și ieșire, fundal întunecat ușor și blur. Pagina nu se deplasează.
- Închiderea este verificată prin X, click pe fundal, Escape, alegerea unei opțiuni, repetarea opțiunii curente, helperul pentru Back nativ și redimensionarea la desktop. Preferința de mișcare redusă închide imediat. Focusul revine la butonul de meniu.
- Pictograme SVG pentru tema activă: soare în tema luminoasă și lună cu stele în tema întunecată; fără emoji. Starea, aria-label și persistența după reîncărcare sunt verificate.
- Android configurează barele sistemului și fundalul rădăcinii cu `#101422`, iconografie albă și controlul contrastului. Setările sunt reaplicate la revenirea în aplicație și acoperă fundalul pentru edge-to-edge. Resursele APK compilate confirmă culorile și cele două atribute windowLight false. Aspectul real al barelor sistemului necesită verificarea pe un telefon; mediul este Linux.
- APK 1.0.2 / versionCode 3 construit și verificat cu apksigner (v2/v3). Identitatea, originea datelor și cheia de semnare au fost păstrate.
- Instalatorul text verifică 112 active și produce APK și EXE identice cu pachetele construite, inclusiv pictograma Windows. Capturi mobile pentru ambele teme și meniul deschis sunt în workspace/artifacts. Nu s-a publicat nimic automat.

## 18 noiembrie 2026 — designul aprobat și pictogramele native

- `pytest -q`: **101 passed**, 0 failed, 0 skipped, 78,83 s. Cele 3 teste Node pentru alimentație au trecut. Verificările Ruff au trecut.
- Interfața revine la referința din `device/design/approved-desktop.png`: antet orizontal, fundal alb, panou bleu cu calendar și cardul închis pentru jurnal. Funcțiile offline rămân disponibile. Browserul verifică și meniul pe telefon, închiderea lui pe pagina deja activă și absența depășirii orizontale la 390 px.
- Logo-ul și pictogramele conțin cele două linii bleu cerute. Exportul PNG are două benzi separate, în culoarea RGB (168, 220, 231). Nu conține litere.
- Windows: pictograma ICO este inclusă în fereastră și în toate cele 4 resurse de pictogramă ale executabilului (16, 32, 48, 256 px). Testul verifică datele fiecărei resurse, structura PE păstrată și aplicarea repetată identică.
- Android: icon și roundIcon folosesc resursa adaptivă, cu marcaj bleu pe fundal alb. Versiune 1.0.1, versionCode 2; identitatea aplicației și cheia de semnare au fost păstrate. APK verificat cu apksigner, scheme v2 și v3 valide.
- Instalatorul text actualizat verifică 111 active. Extragerea completă produce APK și EXE identice octet cu octet cu pachetele din cloud, inclusiv modificarea pictogramei Windows. Cheia privată nu este distribuită.
- Pachetele sunt reconstruite; rularea nativă pe Windows și pe telefon fizic nu este disponibilă în mediul Linux. Nu s-a publicat nimic automat.

## 17 noiembrie 2026 — funcțiile offline

- `pytest -q`: **98 passed**, 0 failed, 0 skipped, 88,35 s. Un avertisment existent Starlette/httpx, fără eroare de test.
- `node --test device/tests/nutrition.test.mjs`: **3 passed**, 0 failed.
- `ruff check` și `ruff format --check`, inclusiv `device/`: reușite, 51 de fișiere Python.
- Chromium cu rețeaua dezactivată, active locale interceptate la originea HTTPS Android: motor Pyodide/Pydantic real, trei programe, alegerea programului, schimbarea săptămânii, înregistrarea seriilor, greutatea corporală și graficul, trei meniuri, 21 de mese, înlocuirea unui preparat, fotografie și rețetă integrală, schimbare PIN, PIN vechi respins, reîncărcare cu persistență, export/import și maximum patru profiluri. Zero cereri către servicii externe și zero erori JavaScript în acest test.
- Testele Python verifică respectarea restricțiilor, recomandările după dovezi repetate, acceptarea explicită, păstrarea săptămânilor trecute și a prescripțiilor, respingerea propunerilor expirate și a jurnalelor duplicate.
- Toate cele 78 de rețete au fotografie JPEG locală, ingrediente, preparare completă, calorii și timp preluate din DOCX. Testele de alimentație acoperă cele 9 combinații obiectiv/stil alimentar, excluderi, alternative, pool insuficient și legătura cu zilele/versiunea programului.
- Exportul vechi citește o bază SQLite în WAL, nu modifică fișierul original și nu exportă hash-uri de parole sau sesiuni.
- APK construit cu SDK 35/build-tools 35.0.0, verificat cu `apksigner`: schemele v2 și v3 valide, un semnatar. `aapt dump badging`: pachet `ro.getfit.app`, versiune 1.0.0, min SDK 26, target SDK 35, activitate de lansare validă. Nu conține permisiunea INTERNET.
- Windows: runtime Electron x64 original verificat prin SHA-256, surse și runtime Python/WASM incluse în `resources/app/web`; executabilul are antet PE valid. Este pachet portabil, fără semnătură comercială de editor.
- Instalatorul text (~179 KB) a fost testat cu documentul original, runtime-urile oficiale deja verificate și extragere completă Windows. Cele 107 active sunt verificate SHA-256. APK-ul reconstruit este identic octet cu octet cu APK-ul semnat în cloud; cheia privată nu se livrează. Testul de reconstrucție este inclus în cele 98 de teste.
- Inspecție vizuală la 1440 px și 390 px: versiune luminoasă și întunecată, navigare laterală/pe telefon, buton de temă lângă GetFit. La 390 px nu există depășire orizontală.

Mediul de lucru este Linux: APK-ul nu a fost executat pe un telefon fizic, iar executabilul Windows nu a fost lansat nativ. Instalarea, selectarea fișierelor și integrarea cu sistemul de operare trebuie probate și pe dispozitivele utilizatorului. Nu s-a publicat nimic în GitHub, Play Store sau pe un server.

Capturile și pachetele binare se păstrează în workspace/dist, nu în Git. Cheia Android este privată, în cache-ul local de construire; trebuie păstrată pentru semnarea actualizărilor.
