# Instalare și actualizare

[Înapoi la GetFit](../README.md)

## Descarcă versiunea curentă

Folosește [pagina oficială GitHub Releases](https://github.com/Galath96/GetFit/releases/latest). Pachetele pentru Android și Windows includ mediul necesar rulării aplicației.

## Android

1. Pe telefon, descarcă [GetFit-Android.apk](https://github.com/Galath96/GetFit/releases/latest/download/GetFit-Android.apk).
2. Deschide fișierul din lista descărcărilor sau din managerul de fișiere.
3. Dacă Android solicită acceptarea instalării din navigatorul ori managerul de fișiere folosit, confirmă această sursă și revino la instalare.
4. Instalează GetFit, deschide aplicația și creează un profil.

Este necesar Android 8 sau mai nou și un Android System WebView actualizat. Aplicația se distribuie prin GitHub, ca APK; nu este o instalare din Google Play.

### Actualizare

Închide GetFit și instalează noul APK peste versiunea existentă. Păstrează aplicația instalată pentru a menține profilurile locale. Exportă periodic o copie din **Preferințe**.

## Windows

1. Descarcă [GetFit-Windows.zip](https://github.com/Galath96/GetFit/releases/latest/download/GetFit-Windows.zip).
2. Extrage **întreaga arhivă** într-un dosar al calculatorului.
3. Deschide `GetFit-Windows/GetFit.exe` din dosarul extras.
4. Creează un profil și un PIN de șase cifre.

Pachetul este pentru Windows 10/11 pe 64 de biți. Păstrează toate fișierele lângă executabil și pornește aplicația din dosarul extras. Python nu este necesar pentru utilizare.

### Actualizare

Închide vechea fereastră, extrage noua versiune într-un dosar separat și pornește noul `GetFit.exe`. Profilurile se află în spațiul de date al aplicației. Pentru alt dispozitiv, folosește exportul și importul din **Preferințe**.

## Prima utilizare

Profilurile sunt locale: pe același dispozitiv pot exista până la patru profiluri independente. După crearea profilului, completează condițiile antrenamentului, generează cele trei variante și alege programul pentru opt săptămâni.

## Verificarea descărcării

Fiecare versiune include `SHA256SUMS.txt`. În PowerShell, amprenta poate fi calculată astfel:

```powershell
Get-FileHash .\GetFit-Android.apk -Algorithm SHA256
Get-FileHash .\GetFit-Windows.zip -Algorithm SHA256
```

Compară rezultatul cu numele corespunzător din fișierul publicat. Pachetul Windows nu are în prezent o semnătură comercială de editor; Android include semnătura aplicației pentru instalare și actualizare.

## Întrebări frecvente

**Aplicația cere un server sau un cont pe internet?** Profilul se creează pe dispozitiv, iar funcțiile principale rulează local.

**Pot recupera un PIN uitat prin e-mail?** Nu există recuperare online. Păstrează PIN-ul și copiile exportate într-un loc sigur.

**Pot muta un profil între telefon și calculator?** Exportă o copie `.getfit` din **Preferințe**, transfer-o și import-o pe celălalt dispozitiv. Nu există sincronizare automată.

**Folosesc vechea versiune cu SQLite?** Ghidul de [transfer al datelor](../device/README.md#transfer-din-baza-veche) descrie exportul din baza veche și importul într-un profil local.

Pentru o problemă, trimite un [tichet](https://github.com/Galath96/GetFit/issues) cu versiunea GetFit, sistemul de operare și pașii de reproducere.
