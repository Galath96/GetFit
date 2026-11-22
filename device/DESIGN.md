# Designul aprobat

Referință: [interfața anterioară](design/approved-desktop.png). Utilizatorul a cerut păstrarea acestui aspect și, pe 18 noiembrie 2026, folosirea celor două linii bleu ca pictogramă Android și Windows.

- Paletă: `#A8DCE7`, `#101422`, `#FFFFFF`, `#272B3B`.
- Fundal alb, conținut centrat, antet orizontal cu legături și sublinierea paginii active. Pe telefon, același antet cu buton „Meniu”, fără simbol de hamburger. Opțiunile apar într-un panou modal care glisează din dreapta, cu fundal întunecat ușor și blur; închiderea este animată.
- Logo: două linii oblice bleu urmate de „GetFit”. Pictograma de lansare conține doar liniile, fără literă sau text. Android folosește un fundal alb adaptiv; Windows include simbolul în executabil și în fereastră.
- Butonul temei imediat după logo, cu pictograma vectorială a temei active: soare pentru luminoasă, lună cu stele pentru întunecată; fără emoji sau pictograma temei opuse. Stilul întunecat păstrează aceeași structură.
- Barele Android pentru notificări și navigarea sistemului sunt `#101422`, cu simboluri albe, inclusiv în tema luminoasă.
- Acasă: panou fotografic în paleta aprobată, cu „Mai multă claritate. În ritmul tău.” și calendarul cu antet închis; trei carduri pentru obiectiv, ritm și săptămâna programului; programul în curs lângă cardul închis pentru jurnal.
- Butoane principale închise; buton bleu în cardul închis. Carduri albe cu contur fin și colțuri rotunjite.
- Rețetele, profilurile, jurnalul și recomandările se integrează în această identitate. Funcțiile noi nu justifică schimbarea structurii aprobate.

Bara laterală, sigla „g.” și panoul foarte pal cu cercuri au fost o abatere de la referință și au fost eliminate. O altă schimbare de direcție vizuală necesită o cerere nouă a utilizatorului.

Surse: `web/brand-mark.svg`, `web/icon.svg`, `web/app.css`. PNG/ICO se pot reexporta cu `python device/tools/render_icons.py` (Inkscape și Pillow pentru dezvoltare). Pachetele includ deja exporturile, fără aceste dependențe pe dispozitivul utilizatorului.

## Actualizarea fotografică — 23 noiembrie 2026

Utilizatorul a cerut fotografii de fitness pe toate ecranele, în același stil, păstrând gama de culori. Referința nouă este un aspect editorial cu persoane în sală, tonuri reci, suprafețe curate și conținut lizibil pe telefon și PC.

- Patru imagini originale generate pentru GetFit: sală/încălzire, antrenament cu ganteră, jurnal după antrenament și alimentație. Aceeași lumină naturală și paletă rece, desaturată, cu accente bleu.
- Profiluri, Acasă și Preferințe folosesc scena de sală; Generează, alegerea programului și Exerciții folosesc antrenamentul; Planurile mele, jurnalul și Progres folosesc scena cu jurnalul; Alimentație folosește fotografia culinară în același stil.
- Panouri fotografice cu gradient bleumarin, titluri albe și accente bleu; aceeași tratare în ambele teme. Fundalul paginii preia discret fotografia, iar cardurile și formularele au suprafețe opace. Calendarul de pe Acasă și structura navigării sunt păstrate.
- Focalizare și dimensiuni adaptate pe telefon. Fotografiile sunt decorative, nu înlocuiesc instrucțiunile exercițiilor. Fotografiile rețetelor din document sunt păstrate.
- Imaginile WebP sunt incluse în pachete și funcționează offline, fără servicii externe. Proveniența și amprentele sunt în `web/visuals/provenance.json`.
- Surse: `web/visuals.css`, `web/visuals/`, integrarea comună în `web/app.mjs`.

Modelul 3D aprobat este salvat separat în `../design/approved-models/athlete-v1/`, cu fișier Blender, planșa aprobată, licența activelor și amprente SHA-256. Actualizarea interfeței nu îl modifică.
