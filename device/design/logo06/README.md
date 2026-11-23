# GetFit — identitatea 06

Varianta aleasă de utilizator la 23 noiembrie 2026. Semnătura GetFit are litere înclinate, o legătură t–F și accent bleu; monograma GF este simbolul pentru pictograme și începutul animației. Antetul păstrează simbolul lângă nume, iar subsolul folosește semnătura.

`geometry.json` este sursa vectorială comună, conturată după cele două imagini de producție generate pe baza variantei 06. Geometria este fixă și independentă de fonturi. Culorile sunt normalizate la #A8DCE7 și #101422; versiunea inversă folosește alb, iar pictogramele au fundal #272B3B. Imaginile-sursă sunt identificate în JSON; nu sunt necesare pentru exporturile ulterioare.

```bash
python device/tools/render_brand.py
python device/tools/render_icons.py
```

Primul script sincronizează SVG-urile, monograma din Android și marcajele SVG în HTML. Al doilea exportă PNG/ICO, cu Inkscape și Pillow disponibile pentru dezvoltare. Aceste unelte nu sunt necesare utilizatorului aplicației.

Nu edita independent contururile platformelor: modifică geometria comună și regenerează exporturile. La regenerarea HTML poți aplica Prettier; aceasta nu schimbă geometria. Testele compară contururile Android/SVG și verifică resursele ICO din executabil.

## Pornire

Secvența normală are 2000 ms, inclusiv estomparea de 340 ms: GF se conturează și se umple, apare GetFit, apoi interfața profilurilor. Tema se aplică din stocarea locală înainte de primul cadru. Navigarea nu reexecută intro-ul. Mișcarea redusă folosește marca statică și o așteptare de numai 200 ms.

`boot.js` aplică tema și include recuperarea după o eroare de încărcare; `startup.mjs` așteaptă prima vedere și deblochează interfața. `brand.css` conține animațiile și regulile de dimensiune. Nu se rulează un GIF sau un video în aplicație; clipurile de prezentare sunt înregistrări ale interfeței reale.
