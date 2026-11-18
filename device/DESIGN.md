# Designul aprobat

Referință: [interfața anterioară](design/approved-desktop.png). Utilizatorul a cerut păstrarea acestui aspect și, pe 18 noiembrie 2026, folosirea celor două linii bleu ca pictogramă Android și Windows.

- Paletă: `#A8DCE7`, `#101422`, `#FFFFFF`, `#272B3B`.
- Fundal alb, conținut centrat, antet orizontal cu legături și sublinierea paginii active. Pe telefon, același antet cu buton „Meniu”, fără simbol de hamburger. Opțiunile apar într-un panou modal care glisează din dreapta, cu fundal întunecat ușor și blur; închiderea este animată.
- Logo: două linii oblice bleu urmate de „GetFit”. Pictograma de lansare conține doar liniile, fără literă sau text. Android folosește un fundal alb adaptiv; Windows include simbolul în executabil și în fereastră.
- Butonul temei imediat după logo, cu pictograma vectorială a temei active: soare pentru luminoasă, lună cu stele pentru întunecată; fără emoji sau pictograma temei opuse. Stilul întunecat păstrează aceeași structură.
- Barele Android pentru notificări și navigarea sistemului sunt `#101422`, cu simboluri albe, inclusiv în tema luminoasă.
- Acasă: panou bleu cu „Mai multă claritate. În ritmul tău.” și calendarul cu antet închis; trei carduri pentru obiectiv, ritm și săptămâna programului; programul în curs lângă cardul închis pentru jurnal.
- Butoane principale închise; buton bleu în cardul închis. Carduri albe cu contur fin și colțuri rotunjite.
- Rețetele, profilurile, jurnalul și recomandările se integrează în această identitate. Funcțiile noi nu justifică schimbarea structurii aprobate.

Bara laterală, sigla „g.” și panoul foarte pal cu cercuri au fost o abatere de la referință și au fost eliminate. O altă schimbare de direcție vizuală necesită o cerere nouă a utilizatorului.

Surse: `web/brand-mark.svg`, `web/icon.svg`, `web/app.css`. PNG/ICO se pot reexporta cu `python device/tools/render_icons.py` (Inkscape și Pillow pentru dezvoltare). Pachetele includ deja exporturile, fără aceste dependențe pe dispozitivul utilizatorului.
