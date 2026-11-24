# GetFit — probă cu telefonul

Proba curentă are 16,8 secunde, 1920 × 1080, 30 fps, MP4 H.264/AAC. Arată casa lui Jason, telefonul din înregistrarea utilizatorului, înlocuirea pictogramei Fitness cu GF, selecția și apăsarea ei, animația GetFit, tranziția către aplicația reală și identitatea de final. Textele sunt în română. Versiunea curentă conține numai efectele de apăsare și tranziție. Muzica veche a fost eliminată. Piesa preferată este Lady Gaga — Poker Face; fișierul audio nu a fost încă furnizat.

Înregistrările originale sunt păstrate separat. Scriptul nu modifică aplicația sau datele utilizatorilor. Captura GetFit folosește un profil fictiv Jason într-un context temporar al browserului. Proba este un montaj, nu o integrare în joc.

## Fișiere și reluarea exportului

Arhiva `GetFit-proba-mobil-dinamic-editabil.zip` conține cele două surse folosite, înregistrarea GetFit, identitatea vizuală, fișierul de urmărire a ecranului și scriptul. `sources.json` descrie sursele; `output/capture.json` indică înregistrarea interfeței. Căile sunt relative la proiect.

Necesită Python 3.12 sau ulterior, FFmpeg în PATH și bibliotecile:

```sh
python -m pip install numpy pillow opencv-python-headless
python render_phone_preview.py --sources sources.json --assets assets --out output
```

Pe Linux, fontul implicit este DejaVu Sans. Pe Windows, schimbați cele două căi către font din script cu o cale locală, de exemplu `C:/Windows/Fonts/arial.ttf`.

## Puncte de editare

- 00:00–00:02,80: casa, titlul.
- 00:02,80–00:07,65: telefonul, navigarea spre GF și apăsarea.
- 00:07,65–00:08,20: zoom pe telefon; aplicația încă nu apare separat.
- 00:08,20–00:08,85: pornirea aplicației în centrul cadrului, fără deplasare laterală.
- 00:08,85–00:09,55: aplicația se deplasează din centru spre dreapta, continuând animația de pornire.
- 00:09,55–00:14,80: interfața mobilă și meniul lateral.
- 00:14,80–00:16,80: identitatea de final.

Urmărirea în perspectivă folosește puncte optice pe ecran și o omografie verificată în ambele direcții. `phone-tracking.json` păstrează patrulaterele urmărite de la 15,30 s până la sfârșitul sursei, plus numărul punctelor valide. Poziția inițială a ecranului și timpii sunt editabili în script.

Fișierele MP4 finale au fost decodate complet pentru verificare; cadrele din principalele etape au fost inspectate. Proba așteaptă evaluarea utilizatorului înaintea montajului complet.

## Revizia v2 — selecția aplicației existente

Pictograma Fitness din rândul al doilea, coloana a doua, este înlocuită cu GF. Se păstrează navigarea utilizatorului către acea poziție. Eticheta devine GetFit, urmată de o apăsare de 0,1 s și deschiderea din pictograma selectată. Timpul de așteptare înainte de navigare este scurtat; ultima poziție a telefonului este menținută pe durata animației și a apropierii. Durata totală rămâne 15,8 s.

## Revizia v3 — tranziție dinamică și interfață mobilă

Captura desktop este înlocuită de o înregistrare a interfeței mobile, la un viewport de 390 × 844. Formatul filmului rămâne 16:9; ecranul mobil este încadrat vertical, lângă textul românesc „Rutina ta. Oriunde.”. După lansare, apropierea durează 0,65 s, cu ușoară depășire și stabilizare. Meniul se deschide și se închide în aplicația reală.

Pentru adăugarea fișierului muzical furnizat de utilizator:

```sh
python render_phone_preview.py --sources sources.json --assets assets --out output --music "Poker Face.mp3" --music-start 0
```

Parametrul `--music-start` indică secunda de început a fragmentului. Până la primirea audio-ului, exportul are doar sunetele originale ale tranziției; nu conține piesa solicitată și nu pretinde sincronizare cu ritmul ei.

## Revizia v4 — zoom, centru, apoi dreapta

Cele trei mișcări sunt secvențiale: zoom-ul se încheie înainte ca aplicația să apară separat; ecranul de pornire rămâne apoi în centru timp de 0,65 s; deplasarea spre dreapta durează alte 0,70 s și păstrează animația de pornire activă. Interfața mobilă se vede după această deplasare. Durata curentă este 16,8 s. Numele arhivei cu această revizie este `GetFit-proba-zoom-centru-dreapta-editabil.zip`.

## Variantele curente — pornire în telefon înaintea zoom-ului

`render_transition_options.py` creează trei probe de câte 7 secunde, plus comparația de aproximativ 21 s. Toate păstrează perspectiva camerei și pornesc animația în telefon înaintea apropierii. Diferă doar tranziția: apropiere continuă, zoom cu impuls cyan sau zoom cu tăietură. Aceasta este direcția curentă; ordinea din proba v4 este păstrată ca istoric.

```sh
python render_transition_options.py --sources sources.json --tracking output/phone-tracking.json --startup GetFit-pornire-telefon-1.1.1.mp4 --mobile sources/getfit-home-jason-mobil.mp4 --assets assets --out variante
```

Opțional, `--style 1`, `--style 2` sau `--style 3` exportă doar varianta indicată. Piesa muzicală rămâne în așteptarea fișierului utilizatorului; probele conțin doar efecte.

## Proba curentă după referință — 60 fps

`render_seamless_transition.py` folosește aceeași omografie pentru imaginea aplicației și pentru cadrul filmat. Traseul are accelerație și decelerație continue, eșantionare temporală pentru blur și păstrează pornirea în telefon înaintea zoom-ului. Exportul are 7,5 s la 1920 × 1080, 60 fps. După încărcare se folosește o captură reală a paginii mobile; această probă nu simulează interacțiuni noi.

În arhiva `GetFit-tranzitie-continua-editabil.zip`:

```sh
python render_seamless_transition.py --sources sources.json --tracking output/phone-tracking.json --startup-dir startup --home home-jason.png --assets assets --out proba-continua
```

Cadrele animației reale sunt incluse în `startup`. Pentru recapturare după schimbarea identității aplicației, `capture_startup_frames.py --web CALE_CATRE_DEVICE_WEB --out startup` necesită Playwright și Chromium. `camera-path.json` salvează coordonatele traseului pentru editare. Muzica preferată rămâne în așteptarea fișierului audio.
