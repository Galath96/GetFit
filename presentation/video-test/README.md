# GetFit — probă cu telefonul

Proba are 15,8 secunde, 1920 × 1080, 30 fps, MP4 H.264/AAC. Arată casa lui Jason, telefonul din înregistrarea utilizatorului, înlocuirea pictogramei Fitness cu GF, selecția și apăsarea ei, animația GetFit, tranziția către aplicația reală și identitatea de final. Textele sunt în română. Muzica instrumentală este sintetizată în script, la 108 BPM, fără voce.

Înregistrările originale sunt păstrate separat. Scriptul nu modifică aplicația sau datele utilizatorilor. Captura GetFit folosește un profil fictiv Jason într-un context temporar al browserului. Proba este un montaj, nu o integrare în joc.

## Fișiere și reluarea exportului

Arhiva `GetFit-proba-telefon-editabil.zip` conține cele două surse folosite, înregistrarea GetFit, identitatea vizuală, fișierul de urmărire a ecranului și scriptul. `sources.json` descrie sursele; `output/capture.json` indică înregistrarea interfeței. Căile sunt relative la proiect.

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
- 00:07,65–00:08,60: lansarea GetFit în telefon.
- 00:08,60–00:09,50: apropierea și trecerea la identitatea aplicației.
- 00:09,50–00:13,80: captura aplicației, profilul fictiv Jason.
- 00:13,80–00:15,80: încheierea.

Urmărirea în perspectivă folosește puncte optice pe ecran și o omografie verificată în ambele direcții. `phone-tracking.json` păstrează patrulaterele urmărite de la 15,30 s până la sfârșitul sursei, plus numărul punctelor valide. Poziția inițială a ecranului și timpii sunt editabili în script.

Fișierele MP4 finale au fost decodate complet pentru verificare; cadrele din principalele etape au fost inspectate. Proba așteaptă evaluarea utilizatorului înaintea montajului complet.

## Revizia v2 — selecția aplicației existente

Pictograma Fitness din rândul al doilea, coloana a doua, este înlocuită cu GF. Se păstrează navigarea utilizatorului către acea poziție. Eticheta devine GetFit, urmată de o apăsare de 0,1 s și deschiderea din pictograma selectată. Timpul de așteptare înainte de navigare este scurtat; ultima poziție a telefonului este menținută pe durata animației și a apropierii. Durata totală rămâne 15,8 s.
