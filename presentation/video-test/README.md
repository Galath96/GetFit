# GetFit — probă cu telefonul

Proba are 15,8 secunde, 1920 × 1080, 30 fps, MP4 H.264/AAC. Arată casa lui Jason, telefonul din înregistrarea utilizatorului, înlocuirea pictogramei Fitness cu GF, selecția și apăsarea ei, animația GetFit, tranziția către aplicația reală și identitatea de final. Textele sunt în română. Versiunea curentă conține numai efectele de apăsare și tranziție. Muzica veche a fost eliminată. Piesa preferată este Lady Gaga — Poker Face; fișierul audio nu a fost încă furnizat.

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
- 00:02,80–00:07,20: intrarea în telefon și navigarea în grila existentă.
- 00:07,20–00:07,65: selecția GetFit și scurta apăsare.
- 00:07,65–00:08,00: lansarea GetFit în telefon, accelerată pentru montaj.
- 00:08,00–00:08,65: apropiere rapidă, blur de mișcare și stabilizarea ecranului mobil.
- 00:08,65–00:13,80: captura mobilă, profilul fictiv Jason și meniul lateral.
- 00:13,80–00:15,80: încheierea.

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
