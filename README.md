<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/brand-wordmark-inverse.svg">
    <img src="docs/images/brand-wordmark.svg" alt="GetFit" width="280">
  </picture>
</p>

<p align="center"><strong>Obiectivul tău. Ritmul tău. Programul tău.</strong></p>
<p align="center">Antrenamente personalizate și alimentație, într-o aplicație pentru Android și Windows.</p>

<p align="center">
  <img alt="Versiunea 1.2.0" src="https://img.shields.io/badge/versiune-1.2.0-A8DCE7?labelColor=101422">
  <img alt="Android 8 sau mai nou" src="https://img.shields.io/badge/Android-8%2B-A8DCE7?labelColor=101422">
  <img alt="Windows pe 64 de biți" src="https://img.shields.io/badge/Windows-x64-A8DCE7?labelColor=101422">
  <img alt="Interfață în română" src="https://img.shields.io/badge/limba-rom%C3%A2n%C4%83-A8DCE7?labelColor=101422">
</p>

<p align="center">
  <a href="https://github.com/Galath96/GetFit/releases/latest/download/GetFit-Android.apk"><strong>Descarcă pentru Android</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/Galath96/GetFit/releases/latest/download/GetFit-Windows.zip"><strong>Descarcă pentru Windows</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/Galath96/GetFit/releases/latest">Toate fișierele versiunii curente</a>
</p>

![Ecranul principal GetFit, cu programul săptămânal și acces la jurnal](docs/images/acasa.png)

## Descarcă și începe

| Dispozitiv | Fișier | Instalare |
| --- | --- | --- |
| Android 8+ | [GetFit-Android.apk](https://github.com/Galath96/GetFit/releases/latest/download/GetFit-Android.apk) | Descarcă APK-ul pe telefon și deschide-l pentru instalare. |
| Windows 10/11 x64 | [GetFit-Windows.zip](https://github.com/Galath96/GetFit/releases/latest/download/GetFit-Windows.zip) | Extrage arhiva și pornește `GetFit-Windows/GetFit.exe`. |

Aplicația funcționează fără conexiune la internet după instalare. Creezi un profil local, alegi un PIN și îți construiești programul. Pentru utilizare nu este necesară instalarea Python.

[Instrucțiuni de instalare și actualizare](docs/INSTALL.md) · [Noutăți](CHANGELOG.md) · [Datele tale](docs/PRIVACY.md)

## Cum te ajută GetFit

- **Trei variante, aceeași țintă.** Introduci obiectivul, experiența, zilele disponibile și echipamentul. Alegi dintre trei combinații distincte, construite pentru aceleași condiții.
- **Un program pentru opt săptămâni.** Zilele, exercițiile, încălzirea, seriile și repetările sunt organizate într-un singur loc.
- **47 de exerciții cu animații.** Deschizi detaliile unei mișcări și urmărești demonstrația inclusă în aplicație, cu posibilitate de pauză și reluare.
- **Un jurnal pe fiecare serie.** Înregistrezi repetările sau durata, greutatea de lucru și dificultatea. Greutatea corporală este opțională și se păstrează separat.
- **Ajustări explicate.** După observații repetate, GetFit poate propune modificări și arată motivul. Tu accepți schimbarea înainte să fie aplicată săptămânilor viitoare.
- **78 de rețete și meniuri săptămânale.** Fotografii, ingrediente și preparare completă; preferințele alimentare și zilele de antrenament participă la selectarea meselor.
- **Până la patru profiluri pe dispozitiv.** Fiecare are propriul PIN, program, jurnal și meniu. Copiile de siguranță permit transferul datelor.
- **Temă luminoasă și întunecată.** Aceeași identitate vizuală pe telefon și calculator, cu navigare adaptată ecranului.

## Din aplicație

| Programul tău | Alimentație |
| --- | --- |
| ![Program GetFit organizat pe săptămâni](docs/images/program.png) | ![Rețete și meniuri în GetFit](docs/images/alimentatie.png) |

<details>
<summary><strong>Vezi exercițiile cu animații și interfața pe telefon</strong></summary>

<p><img src="docs/images/exercitii.png" alt="Demonstrație de genuflexiuni, deschisă în catalogul de exerciții" width="850"></p>
<p align="center"><img src="docs/images/telefon.png" alt="Ecranul principal GetFit pe telefon, în tema întunecată" width="270"></p>

Capturile folosesc profiluri fictive. Imaginile prezintă interfața aplicației.

</details>

## De la primul profil la următorul antrenament

1. Creezi un profil și alegi un PIN de șase cifre.
2. Completezi obiectivul, timpul disponibil, locul și echipamentul.
3. Generezi variantele și alegi programul pe care îl urmezi.
4. Înregistrezi fiecare antrenament și completezi evaluările săptămânale.
5. Analizezi recomandările și accepți ajustările potrivite pentru săptămânile viitoare.

Datele sunt păstrate pe dispozitiv, într-un profil criptat. Exportul și importul se găsesc în **Preferințe**. [Cum sunt păstrate datele și copiile](docs/PRIVACY.md).

## Pentru dezvoltatori

GetFit folosește o interfață comună HTML, CSS și JavaScript. Nucleul Python rulează local prin Pyodide și WebAssembly; Electron integrează aplicația în Windows, iar Android folosește WebView. Profilurile sunt păstrate în IndexedDB, cu criptare prin Web Crypto.

```bash
git clone https://github.com/Galath96/GetFit.git
cd GetFit
uv sync --frozen
uv run python device/tools/prepare.py
uv run python device/tools/build_windows_repair.py
uv run pytest -q
node --test device/tests/*.test.*
```

Pentru dezvoltare sunt necesare Python 3.12, [uv](https://docs.astral.sh/uv/) și Node.js. Pregătirea inițială descarcă și verifică mediile de execuție. Testele de interfață folosesc Chromium sau Google Chrome, iar verificarea componentei Android pentru redarea video folosește JDK.

[Ghid de dezvoltare și construire](docs/DEVELOPMENT.md) · [Cum contribui](CONTRIBUTING.md) · [Documentația proiectului](docs/README.md)

| Director | Rol |
| --- | --- |
| [`device/`](device/) | Interfața locală și integrarea cu Android și Windows. |
| [`getfit/`](getfit/) | Modele, catalog, validare, generare și adaptarea programelor. |
| [`tests/`](tests/) și [`device/tests/`](device/tests/) | Verificări Python, JavaScript și de interfață. |
| [`docs/`](docs/) | Instalare, dezvoltare, arhitectură și verificare. |
| [`report/`](report/) | Materialele academice și rezultatele experimentale ale versiunii studiate. |
| [`presentation/`](presentation/) și [`design/`](design/) | Materiale de prezentare, identitate vizuală și prototipuri. |

Varianta FastAPI și SQLite este documentată separat în [ghidul versiunii pentru navigator](docs/legacy-web.md).

## Echipa

**Martînov Maxim · Volcanova Sabina · Nichifor Valeria** — TI-251, Universitatea Tehnică a Moldovei.

Coordonator: **Muntean Mihai, asist. univ.**

Pentru o problemă sau o propunere, deschide un [tichet](https://github.com/Galath96/GetFit/issues). Pentru detalii despre componentele și materialele incluse, consultă [proveniența și licențele](docs/ATTRIBUTIONS.md).
