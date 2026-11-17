# Demonstrația GetFit — joi, 22 octombrie 2026

## Pregătire pe Windows

1. Instalează Python 3.12 cu opțiunea „Add python.exe to PATH”.
2. Dezarhivează proiectul și deschide `porneste.bat`. Prima instalare necesită Internet.
3. Creează un cont cu parola de minimum 12 caractere. Nu există o parolă universală de demo.
4. Lasă consola deschisă; browserul se deschide când aplicația este pregătită.
5. Fă o generare înainte de prezentare și salvează un plan. Astfel îl poți arăta și fără a aștepta o căutare nouă.

Dacă browserul nu se deschide automat, introdu în bara de adresă `http://127.0.0.1:8000`. Dacă portul este deja folosit, oprește copia anterioară. Datele rămân în `var/getfit.db`.

## Traseu de 5–7 minute

**1. Problema rezolvată.** „GetFit generează un program săptămânal din timpul, echipamentul și preferințele utilizatorului. Comparăm trei metaeuristici pe aceeași problemă de optimizare.”

**2. Profilul.** Exemplu: 25 ani, 75 kg, 175 cm, începător, condiție fizică, acasă fără echipament, luni/miercuri/vineri, 30 minute, frecvență 3. Alege o grupă prioritară și exclude un exercițiu. Pentru „fără echipament” nu se pot bifa gantere.

**3. Catalogul.** Arată filtrele și instrucțiunile. Spune deschis că materialele foto/video urmează să fie adăugate din surse verificate.

**4. Generarea.** Selectează „Compară toți”, **20–50 evaluări** pentru viteză și **seed 42**. 100 evaluări pot dura aproximativ 20–30 secunde pentru toți algoritmii pe mașina de test; calculatorul tău poate diferi. Rezultatele se calculează atunci.

**5. Explică rezultatul.**

- SA acceptă uneori soluții mai slabe, în funcție de temperatură.
- TS interzice temporar mișcările inverse; aspirația permite o îmbunătățire validă a celui mai bun scor global.
- ACO construiește planuri cu furnici artificiale, euristici și feromoni care se evaporă.
- Toți folosesc aceeași funcție obiectiv și aceleași restricții; nu își transmit soluții.
- Arată scorul, evaluările, timpul, memoria Python și graficul de convergență.
- Deschide componentele scorului și o zi: durata include încălzirea de 5 minute.

**6. Salvează și exportă.** Salvează programul, deschide-l din „Programe salvate” și exportă JSON/CSV. Modificarea ulterioară a profilului nu rescrie programul salvat.

**7. Progres și experimente.** Adaugă o sesiune și o greutate; arată graficul. Deschide [raportul inițial](demo-results.md): 9 rulări efective. Explică de ce lotul final cere 30 de seed-uri pe scenariu.

## Dacă profesorul întreabă cât este gata

„Avem prototipul funcțional și nucleul algoritmic: trei algoritmi independenți, scor comun, validare, interfață, conturi, salvarea programelor și progres simplu. Rămân experimentele extinse, administrarea completă a contului și jurnalului, anularea joburilor și media verificată.”

Acesta este stadiul intermediar cerut pentru demonstrație. Un procent precum 50–70% este o estimare de etapă, nu o măsurătoare exactă a calității sau a cantității de cod.

Nu declara un algoritm universal cel mai bun pe baza unei generări sau a lotului smoke. Scorul nu este eficiență medicală ori predicție de slăbire. Experimentul final pe toate scenariile nu a fost încă executat.
