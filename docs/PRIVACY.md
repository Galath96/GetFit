# Datele tale în GetFit

[Înapoi la GetFit](../README.md)

## Stocare pe dispozitiv

Aplicația pentru Android și Windows funcționează local. Profilurile, programele, jurnalele și preferințele alimentare sunt păstrate în spațiul aplicației pe dispozitiv. Versiunea distribuită nu transmite aceste date către un server GetFit și nu include servicii de analiză a utilizării.

Fiecare profil are un nume vizibil pe ecranul de alegere și un conținut criptat. Conținutul este protejat prin AES-GCM, cu o cheie derivată din PIN folosind PBKDF2-SHA256. Numele profilului și metadatele necesare accesului rămân vizibile.

## PIN și profiluri

Pe dispozitiv pot exista cel mult patru profiluri. PIN-ul are șase cifre. Schimbarea profilului blochează sesiunea precedentă, iar aplicația blochează sesiunea după o perioadă de inactivitate.

Protecția profilului completează blocarea dispozitivului. PIN-ul nu poate fi recuperat printr-un serviciu online.

## Copii și transfer

Exportul din **Preferințe** produce o copie criptată `.getfit`. Transferul acestei copii între dispozitive este făcut de utilizator. Importul creează un profil separat și respectă limita profilurilor locale.

Păstrează PIN-ul valabil pentru copia exportată: schimbarea PIN-ului curent nu modifică fișierele deja exportate. Două copii pot evolua diferit, deoarece nu există sincronizare automată.

## La raportarea unei probleme

Sunt suficiente versiunea aplicației, sistemul de operare și pașii care produc problema. Ascunde datele personale din capturi și păstrează PIN-urile și copiile de profil în afara tichetelor publice.
