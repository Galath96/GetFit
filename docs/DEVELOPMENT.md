# Dezvoltare și construire

[Înapoi la GetFit](../README.md) · [Indexul documentației](README.md)

## Pregătirea surselor

Necesită Python **3.12**, [uv](https://docs.astral.sh/uv/), Node.js și acces la internet pentru prima pregătire a dependențelor.

```bash
git clone https://github.com/Galath96/GetFit.git
cd GetFit
uv sync --frozen
uv run python device/tools/prepare.py
uv run python device/tools/build_windows_repair.py
```

Catalogul, animațiile, rețetele și fotografiile sunt incluse în surse. `prepare.py` construiește `dist/device/web`, descarcă mediul Pyodide și dependențele sale și verifică integritatea fișierelor. Reimportarea documentului alimentar este opțională; instrucțiunile sunt în [ghidul pentru dispozitive](../device/README.md).

## Verificări

```bash
uv run pytest -q
node --test device/tests/*.test.*
uv run ruff check getfit scripts migrations tests device
uv run ruff format --check getfit scripts migrations tests device
```

Testele de interfață folosesc Chromium sau Google Chrome disponibil în `PATH`. Testul redării parțiale Android folosește `javac` și `java`. Testele folosesc date fictive și baze temporare.

Navigatorul folosit pentru verificarea animațiilor trebuie să poată decoda H.264/MP4. În GitHub Actions este selectat Google Chrome. Constructorul `build_windows_repair.py` generează scriptul verificat de testele transferului pe Windows, inclusiv pe căi cu spații.

Verificarea APK-ului semnat și a instalatorului exact este executată când pachetele respective sunt construite. Construirea pe Linux și testele automate completează probele pe dispozitive; nu le înlocuiesc.

## Pachete pentru dispozitive

```bash
uv run python device/tools/package.py --windows --android
```

Pentru Android sunt necesare Java JDK, Android SDK 35 și build-tools 35.0.0. Pentru Windows se pregătește distribuția Electron x64. Rezultatele sunt în `dist/device/`.

Cheia Android este păstrată în afara surselor, în dosarul local de construire. Pentru o cheie proprie, constructorul acceptă `GETFIT_KEYSTORE` și `GETFIT_KEYSTORE_PASSWORD`. Păstrează aceeași cheie pentru actualizări compatibile; cheia și parola nu se includ în Git.

Comportamentul constructorului, versiunile mediilor și verificările sunt în [device/README.md](../device/README.md#construire).

## Organizare

- `getfit/optimization/`: construirea, validarea și evaluarea programelor.
- `device/engine/`: adaptorul dintre interfață și nucleul Python.
- `device/web/`: interfața comună, stocarea profilurilor și alimentația.
- `device/windows/`: fereastra Electron și integrarea locală.
- `device/android/`: integrarea Android, activele locale și redarea video.
- `tests/` și `device/tests/`: verificările aplicației.

Varianta pentru navigator și SQLite este păstrată pentru compatibilitate și analiză. [Ghidul acestei versiuni](legacy-web.md) descrie pornirea ei separat de aplicațiile native.

## Pregătirea unei versiuni

1. Verifică sursele și rulează testele relevante.
2. Construiește pachetele și probează-le pe sistemele țintă.
3. Păstrează semnătura Android și generează amprentele SHA-256.
4. Atașează pachetele în GitHub Releases cu numele stabile `GetFit-Android.apk` și `GetFit-Windows.zip`, alături de `SHA256SUMS.txt`.
5. Publică notele versiunii și verifică legăturile din README și QR.

QR-ul pentru prezentare folosește `https://github.com/Galath96/GetFit/releases/latest`. Următoarea versiune publicată actualizează destinația, păstrând același QR.

Pentru distribuirea unor pachete deja construite și semnate, fluxul manual **Publicarea pachetelor verificate** poate prelua o ramură temporară de transfer. El reconstituie fișierele, verifică dimensiunile și amprentele declarate și le atașează versiunii pregătite. Ramura de transfer este eliminată după verificarea încărcării; pachetele distribuite rămân în Releases.
