# INTRODUCERE

Planificarea antrenamentelor presupune corelarea obiectivului personal cu timpul disponibil, experiența și echipamentul. Recomandările generale privind activitatea fizică oferă orientare, însă organizarea unei săptămâni concrete rămâne individuală. O aplicație informatică poate sprijini această organizare prin programe executabile și evidența rezultatelor, fără a transforma regulile software într-o validare clinică a antrenamentului [CITE:WHO].

Tema lucrării este „GetFit – aplicație pentru optimizarea și generarea programelor personalizate de antrenament”. Problema abordată constă în construirea unor combinații de exerciții care respectă simultan zilele disponibile, durata sesiunilor, nivelul, echipamentul, excluderile și limitările declarate. Dintre soluțiile compatibile se urmăresc o distribuție mai potrivită a volumului, utilizarea rezonabilă a timpului și varietatea exercițiilor.

Scopul proiectului este dezvoltarea unei aplicații funcționale care generează trei variante, permite alegerea unui program de opt săptămâni și folosește jurnalele pentru recomandări explicate. Obiectivele sunt abstractizarea problemei, definirea datelor și restricțiilor, construirea unui scor comun, implementarea algoritmilor și realizarea interfeței. Sunt urmărite și persistența locală, protecția profilurilor, înregistrarea seriilor și integrarea rețetelor.

Metodele studiate sunt Simulated Annealing, Tabu Search și Ant Colony Optimization. Acestea explorează același spațiu de programe și folosesc aceeași evaluare. Cercetarea utilizează rulări repetate cu seed-uri controlate și bugete egale în fiecare comparație. Rezultatele brute sunt păstrate, astfel încât tabelele, graficele și interpretările să poată fi verificate. Testarea funcțională este analizată separat de performanța căutării.

Versiunea analizată este GetFit 1.1.1. Interfața HTML, CSS și JavaScript este comună variantelor Electron pentru Windows și WebView pentru Android. Nucleul Python rulează local prin Pyodide într-un worker, iar profilurile sunt păstrate criptat în IndexedDB. Implementarea web mai veche și baza SQLite din depozit sunt delimitate de versiunea actuală. Modificările programului se aplică numai după acceptare, iar modulul de alimentație folosește datele documentului furnizat pentru proiect.

Primul capitol prezintă domeniul și formularea problemei. Al doilea explică scorul și algoritmii, al treilea descrie implementarea, iar ultimul analizează verificările și măsurătorile. Anexa A conține fragmentele de cod, Anexa B profilurile și reproducerea experimentelor, Anexa C catalogul, iar Anexa D capturi ale interfeței. Lucrarea descrie funcțiile livrate și precizează separat limitele și dezvoltările propuse.

# 1 ANALIZA DOMENIULUI ȘI FORMULAREA PROBLEMEI

Înaintea alegerii algoritmilor trebuie precizat ce constituie o soluție utilizabilă. În GetFit, o soluție nu este o listă liberă de exerciții, ci un program săptămânal structurat, verificat în raport cu un profil. Analiza domeniului urmărește transformarea preferințelor utilizatorului în date explicite și separarea condițiilor obligatorii de criteriile după care sunt comparate soluțiile valide. Această separare este păstrată atât în motorul de calcul, cât și în interfața aplicației.

## 1.1 Contextul utilizării și scopul aplicației

Un utilizator poate avea același obiectiv cu o altă persoană, dar un program practic diferit: zilele libere, durata sesiunilor și echipamentul pot să nu coincidă. Chiar și în cazul aceleiași persoane, o listă de exerciții poate deveni nepotrivită atunci când se schimbă locul antrenamentului sau dificultatea resimțită. Problema informatică este, prin urmare, una de selecție și organizare sub restricții, urmată de păstrarea unei evidențe care permite revizuirea deciziilor.

O primă alternativă de proiectare ar fi utilizarea unor șabloane fixe. Aceasta oferă rezultate rapide și ușor de explicat, dar numărul combinațiilor disponibile este limitat de șabloanele pregătite. O a doua alternativă este alegerea prin reguli locale: se selectează succesiv exerciții compatibile până la ocuparea timpului. Această metodă este utilă pentru construirea unei soluții inițiale, însă nu compară în mod suficient combinațiile deja realizate. A treia alternativă, adoptată în nucleul GetFit, adaugă căutarea metaeuristică peste reprezentarea și validarea comune. Comparația privește alternative de proiectare, fără a atribui unor produse comerciale funcționalități neverificate.

Aplicația urmărește să reducă numărul deciziilor tehnice cerute utilizatorului. În interfața curentă nu sunt afișate temperatura, feromonii sau scorurile algoritmilor. Sunt solicitate informațiile necesare construirii programului și sunt oferite trei variante, cu același obiectiv și aceleași zile. Utilizatorul poate vedea exercițiile și dozarea lor înainte de a alege. Strategia de căutare rămâne documentată în cod și în analiza academică, fără a deveni o condiție pentru folosirea aplicației.

Programul ales este organizat pe opt săptămâni. Inițial, structura săptămânală selectată este copiată în cele opt poziții ale programului; nu sunt optimizate independent opt săptămâni și nu este promisă o periodizare sportivă automată. Diferențele ulterioare sunt introduse prin recomandări sau înlocuiri acceptate. Această caracteristică oferă o bază stabilă pentru înregistrarea antrenamentelor și face verificabilă legătura dintre prescripția inițială și modificările viitoare.

Alimentația completează fluxul de utilizare prin rețete și meniuri săptămânale. Selectarea rețetelor ține cont de preferințele introduse și de zilele de antrenament, însă nu reprezintă o prescripție nutrițională individuală. Caloriile sunt aproximări pentru porția descrisă în documentul sursă. Această delimitare păstrează scopul lucrării în domeniul aplicațiilor software: organizarea, filtrarea, căutarea și evidența datelor, fără a substitui evaluarea unui specialist.

Figura 1.1 sintetizează traseul urmărit în aplicație. Săgeata de întoarcere către program reprezintă o recomandare care necesită confirmare, nu o modificare automată produsă la fiecare completare a jurnalului.

[FIG:user-flow|1.1|Relația dintre profil, program, antrenament și recomandare]

## 1.2 Cerințe funcționale și nefuncționale

Cerințele funcționale principale sunt formulate în tabelul 1.1. Acestea descriu acțiuni observabile, astfel încât implementarea și testarea să poată fi raportate la aceeași listă. Crearea profilului, de exemplu, nu este considerată încheiată numai prin apariția unui formular: profilul trebuie să poată fi redeschis cu PIN-ul corect, iar datele unui profil blocat nu trebuie să rămână accesibile prin sesiunea precedentă.

[TABLE:requirements]

Profilul conține obiectivul, experiența, zilele disponibile, minutele pentru fiecare zi, mediul, echipamentul și preferințele. Pot fi selectate cel mult trei grupe prioritare. Limita este o regulă explicită a modelului de date și este verificată înaintea optimizării. Exercițiile preferate și cele excluse nu se pot suprapune. O excludere constituie o condiție de eligibilitate, în timp ce o preferință influențează scorul numai în cadrul soluțiilor compatibile.

Pentru aplicația locală sunt permise cel mult patru profiluri, fiecare cu PIN de șase cifre. Datele sunt păstrate pe dispozitiv, iar trecerea la alt profil blochează sesiunea anterioară. Exportul și importul oferă transferul unei copii criptate. Nu există sincronizare automată între dispozitive și nici recuperare online a PIN-ului. Aceste proprietăți definesc comportamentul efectiv al sistemului, nu funcții amânate care ar putea fi confundate cu implementarea actuală.

Cerințele nefuncționale includ funcționarea fără un server HTTP al aplicației, menținerea responsivității interfeței în timpul căutării și validarea consecventă a datelor. Nucleul Python este executat într-un worker, astfel încât operațiile de generare să nu ruleze în firul principal al interfeței. Documentația Pyodide descrie această separare și mecanismul de comunicare prin mesaje [CITE:PYODIDE]. Durata generării depinde însă de dispozitiv și de încărcarea runtime-ului; aplicația afișează o stare de lucru, fără a garanta un timp identic pe orice telefon.

O altă cerință este lizibilitatea pe ecrane de dimensiuni diferite. Navigarea pe calculator rămâne în antet, iar pe telefon este folosit un panou lateral. Tema și preferința de mișcare redusă sunt tratate în interfață. Pentru partea algoritmică, cerința esențială este ca aceeași funcție de validare să fie utilizată în construcție, în evaluare și la acceptarea modificărilor. Un rezultat cu scor ridicat nu poate evita aceste verificări.

## 1.3 Datele problemei și restricțiile soluției

Catalogul efectiv conține 74 de exerciții și 16 activități pentru încălzire. Pentru fiecare exercițiu sunt stocate identificatorul, familia mișcării, grupa principală, contribuțiile secundare, echipamentul, nivelul și instrucțiunile. Familia grupează variante ale aceleiași mișcări; astfel, flotările la perete și alte variante de flotări pot fi tratate drept alternative, fără a fi introduse repetitiv în aceeași sesiune. Distribuția catalogului pe grupe este prezentată în tabelul 1.2; lista completă se găsește în Anexa C.

[TABLE:catalog-counts]

Profilul este validat prin modelele Pydantic. Sunt controlate tipurile, intervalele numerice și relațiile dintre câmpuri, de exemplu unicitatea zilelor și compatibilitatea dintre mediul declarat și echipament. Validatorii de model permit verificări care depind de mai multe câmpuri, nu doar de valoarea izolată a unui număr [CITE:PYDANTIC]. În implementare, vârsta este limitată la 18–80 de ani, nivelul la 1–3, iar frecvența la 1–6 sesiuni pe săptămână. Aceste limite descriu domeniul acceptat de program, fără a constitui criterii medicale de eligibilitate.

Soluția este reprezentată prin zile, iar fiecare zi conține prescripții discrete: exercițiu, serii, repetări sau secunde și pauză. Există între două și opt exerciții într-o sesiune. Numărul zilelor trebuie să coincidă cu frecvența, zilele trebuie să fie distincte și să aparțină disponibilității declarate. Pentru fiecare exercițiu se verifică nivelul, echipamentul, mediul, limitările și lista de excluderi. În aceeași zi nu este permisă repetarea unei familii de exerciții.

Sunt aplicate limite de 18, 24 și 28 de serii pe sesiune pentru nivelurile 1, 2 și 3. Volumul principal al unei singure grupe nu poate depăși opt serii în acea zi. Încălzirea trebuie să fie cea determinată de catalog, să fie compatibilă și să totalizeze exact 300 de secunde. Ordinea urmărește plasarea mișcărilor compuse înaintea celor de izolare și a menținerilor pentru trunchi. Timpul estimat al sesiunii trebuie să se încadreze în bugetul zilei.

Formal, profilul utilizatorului este notat cu \(U\), iar spațiul finit al programelor reprezentabile prin catalog și prescripții este notat cu \(\mathcal{X}\). Mulțimea fezabilă este definită în relația (1.1), folosind același criteriu de validare ca implementarea.

[EQ:1.1|\mathcal{F}(U)=\{x\in\mathcal{X}\mid\operatorname{validate}(x,U)=\varnothing\}]

În relația (1.1), \(\mathcal{F}(U)\) include numai programele fără încălcări. Obiectivul teoretic este exprimat prin relația (1.2), în care \(Q\) este scorul detaliat în capitolul al doilea.

[EQ:1.2|Q(x^*)=\max_{x\in\mathcal{F}(U)}Q(x)]

Relația (1.2) definește ținta optimizării, fără a afirma că o metaeuristică o atinge într-un buget finit. Dacă mulțimea fezabilă este vidă, aplicația trebuie să explice incompatibilitatea datelor, nu să prezinte un program nevalid drept alternativă. Codurile de verificare din tabelul 1.3 leagă formularea problemei de validatorul efectiv.

[TABLE:constraints]

Validarea nu impune ca fiecare grupă musculară să primească același volum și nici ca toate grupele să fie prezente în fiecare zi. Distribuția lor este evaluată prin scor. De asemenea, vârsta, înălțimea și greutatea corporală sunt păstrate în profil, dar formula curentă a scorului nu estimează din ele un necesar energetic sau o intensitate fiziologică. Precizarea acestor limite evită atribuirea unor calcule pe care implementarea nu le efectuează.

## 1.4 Alegerea metodelor și delimitarea optimizării

Numărul programelor posibile crește prin combinarea zilelor, exercițiilor și prescripțiilor. O enumerare exhaustivă ar trebui să analizeze selecții, ordonări și valori discrete ale seriilor sau repetărilor. În plus, multe combinații ar fi eliminate pentru incompatibilitate ori depășirea timpului. O formulă de scor permite compararea candidaților, dar nu elimină singură costul explorării acestui spațiu. Din acest motiv, sunt folosite metode care direcționează căutarea către regiuni promițătoare.

Simulated Annealing este ales pentru mecanismul simplu de deplasare între soluții și pentru acceptarea controlată a unor deteriorări ale scorului. Această posibilitate poate ajuta la depășirea unui optim local, în special atunci când o înlocuire utilă cere mai întâi o reorganizare mai puțin avantajoasă. Metoda pornește de la analogia cu răcirea unui sistem, dar implementarea este un algoritm de maximizare a scorului programului, nu o simulare fizică a antrenamentului [CITE:SA].

Tabu Search introduce o memorie temporară a atributelor unor modificări. Scopul său este reducerea revenirilor imediate și orientarea explorării către alte combinații. O condiție de aspirație permite depășirea interdicției atunci când un candidat valid îmbunătățește cea mai bună valoare cunoscută. Alegerea acestei metode oferă un contrast util față de acceptarea probabilistică din SA: evitarea ciclurilor este exprimată prin memorie și reguli explicite [CITE:TS].

Ant Colony Optimization construiește candidați folosind o combinație între informația euristică și urmele de feromon acumulate în timpul căutării. Sunt generate mai multe programe într-o iterație, iar soluțiile valide influențează alegerile următoare. Metoda este relevantă pentru o problemă de construcție, în care deciziile succesive privesc ziua, poziția și prescripția unui exercițiu. Feromonul este o variabilă numerică a algoritmului, nu o caracteristică a utilizatorului [CITE:ACO].

Cele trei metode sunt comparate cu același buget de evaluări și aceeași funcție obiectiv. Nu este urmărită demonstrarea superiorității universale a unei metode. Catalogul, profilul și bugetul definesc o instanță concretă, iar rezultatele pot diferi între instanțe și seed-uri. În aplicația destinată utilizatorului, varietatea celor trei propuneri este verificată suplimentar după optimizare. Această etapă de diferențiere este separată de experimentul care compară rezultatele algoritmilor în forma lor directă.

Diferențele de mecanism sunt sintetizate în tabelul 1.4. Tabelul exprimă proprietăți ale implementării analizate și nu o ierarhie de performanță. O metodă cu memorie suplimentară poate avea un scor mai bun într-o instanță, dar această memorie are și un cost. De asemenea, reconstruirea unor programe întregi poate oferi alte combinații decât vecinătatea locală, fără a fi obligatoriu mai rapidă.

[TABLE:algorithm-design]

# 2 ALGORITMI ȘI MODELUL DE EVALUARE

Nucleul de calcul este organizat în componente comune pentru descrierea problemei, construcția și repararea candidaților, validare și evaluare. Algoritmii SA, TS și ACO utilizează aceleași componente, dar diferă prin strategia de explorare. Capitolul explică relațiile efectiv implementate și semnificația parametrilor. Scorul este un instrument software de comparație; valoarea lui nu măsoară un rezultat fiziologic și nu reprezintă o probabilitate de succes a antrenamentului.

## 2.1 Reprezentarea programului și construirea candidaților

Clasele WorkoutPlan, WorkoutDay și WorkoutItem formează o reprezentare ierarhică. O zi este identificată prin indexul săptămânii, iar o prescripție referă exercițiul prin identificatorul catalogului. Repetările și durata nu pot fi completate simultan: un exercițiu este fie repetitiv, fie cronometrat. Această diferență este păstrată și în jurnal, unde o valoare exprimată în secunde nu poate fi salvată drept repetări pentru un exercițiu incompatibil.

Pentru fiecare exercițiu sunt enumerate opțiuni permise. Începătorii și obiectivele generale folosesc cel mult trei serii în acest spațiu de căutare; pentru alte combinații pot exista și patru. Obiectivul de forță utilizează variante de 4, 6 sau 8 repetări și o pauză de 120 de secunde. Pentru masă musculară sunt folosite 8, 10 sau 12 repetări și 90 de secunde. Obiectivele generale folosesc 10, 12 sau 15 repetări și 60 de secunde. Exercițiile cronometrate au variante de 20, 30 sau 40 de secunde și pauză de 45 de secunde. Aceste reguli sunt euristici educative explicite ale catalogului.

Timpul unei prescripții este estimat prin relația (2.1). Notația separă lucrul efectiv, pauzele dintre serii și pregătirea exercițiului. Factorul pentru executarea pe fiecare parte se aplică duratei de lucru, așa cum este realizat în funcția item_seconds.

[EQ:2.1|t_i=s_i u_i k_i+(s_i-1)r_i+15]

În relația (2.1), \(s_i\) este numărul seriilor, \(u_i\) este durata unei serii, \(k_i\) este 2 pentru executarea pe fiecare parte și 1 în celelalte cazuri, iar \(r_i\) este pauza. Pentru exercițiile repetitive, durata unei serii este numărul repetărilor înmulțit cu trei secunde. Constanta de 15 secunde reprezintă timpul de pregătire din catalog. Durata sesiunii este dată de relația (2.2).

[EQ:2.2|t_d=300+\sum_{i\in d}t_i+30\max(0,n_d-1)]

În relația (2.2), \(n_d\) este numărul exercițiilor din zi. Încălzirea contribuie cu 300 de secunde, iar între exerciții sunt adăugate tranziții de 30 de secunde. Valorile sunt estimări de planificare, nu măsurători ale unei sesiuni reale. Înregistrarea duratei efective rămâne o operație distinctă.

Construcția selectează opțiuni compatibile, iar repararea încearcă să refacă fezabilitatea unui candidat modificat. Vecinătatea permite schimbări de exercițiu, prescripție, ordine sau structură, conform condițiilor problemei. Validarea este repetată la evaluare; existența unei proceduri de reparare nu este tratată drept garanție implicită că fiecare rezultat intermediar este acceptabil. Pentru reproducibilitate, reprezentarea canonică sortează structurile care nu au ordine semantică și permite compararea stabilă a soluțiilor cu același scor.

## 2.2 Scorul multicriterial, normalizarea și ponderile

Funcția evaluate calculează opt componente. Fiecare exprimă un aspect al programului printr-o valoare între 0 și 1 pentru candidații validați. Componentele sunt combinate cu ponderi nenegative a căror sumă este 1. Ponderile implicite sunt prezentate în tabelul 2.1. Ele sunt comune tuturor algoritmilor și nu sunt modificate în experiment pentru a favoriza o metodă.

[TABLE:weights]

Scorul total este calculat prin relația (2.3). Pentru un program fără încălcări, valoarea se află între 0 și 100. Penalizarea este aplicată candidaților nevalizi și poate produce valori negative. Prin urmare, afirmația „scor între 0 și 100” este valabilă pentru partea multicriterială validă, nu pentru orice stare intermediară posibilă.

[EQ:2.3|Q(x)=100\sum_{j=1}^{8}w_j c_j(x)-1000\sum_{v\in V(x)}\operatorname{sev}(v)]

În relația (2.3), \(x\) este programul, \(w_j\) este ponderea componentei, \(c_j\) este valoarea normalizată, iar \(V(x)\) este mulțimea încălcărilor. Severitatea este stabilită de validator. Cel mai bun rezultat reținut pentru utilizator trebuie să nu conțină încălcări, indiferent de valoarea numerică a unei soluții nevalide.

Potrivirea cu obiectivul folosește o afinitate explicită pentru tipul exercițiului. De exemplu, la obiectivul de forță, o mișcare compusă cu echipament are afinitatea 1, o mișcare compusă fără echipament 0,85, iar alte exerciții repetitive 0,65. Valoarea componentei este media afinităților, ponderată cu seriile. Nu este utilizat un model antrenat pe date sportive, iar aceste coeficiente nu sunt estimați din vârsta sau greutatea utilizatorului.

Volumul unei grupe însumează seriile principale și contribuțiile secundare din catalog. O contribuție secundară de 0,5 adaugă jumătate din seriile exercițiului la grupa respectivă. Echilibrul compară proporțiile volumului obținut cu proporțiile țintă, prin relația (2.4), unde \(\operatorname{clip}(z)=\min(1,\max(0,z))\).

[EQ:2.4|c_{ech}=\operatorname{clip}\left(1-\frac{1}{2}\sum_{m=1}^{8}\left|\frac{V_m}{\sum_l V_l}-\frac{T_m}{\sum_l T_l}\right|\right)]

În relația (2.4), \(V_m\) este volumul obținut pentru grupa \(m\), iar \(T_m\) este ținta sa. Dacă volumele sau țintele totale sunt nule, implementarea folosește valoarea zero pentru această componentă. Potrivirea volumului absolut este calculată separat prin relația (2.5), astfel încât un program cu proporții bune, dar cu volum total diferit, să nu fie confundat cu unul care atinge și țintele absolute.

[EQ:2.5|c_{vol}=1-\frac{1}{8}\sum_{m=1}^{8}\operatorname{clip}\left(\frac{|V_m-T_m|}{\max(T_m,1)}\right)]

Țintele sunt determinate din minutele disponibile, frecvență, obiectiv și nivel. Pentru o grupă prioritară se folosește un coeficient relativ 2, față de 1 pentru celelalte grupe. Aceasta dublează partea relativă a țintei, fără a dubla automat toate seriile exercițiilor respective. Într-un exemplu didactic cu două priorități, suma coeficienților este 10: fiecare prioritate primește 2/10 din ținta totală, iar fiecare dintre celelalte șase grupe primește 1/10. Exemplul explică regula și nu reprezintă un rezultat experimental.

Varietatea este raportul dintre numărul familiilor distincte și numărul prescripțiilor din program. Utilizarea timpului este media rapoartelor dintre timpul estimat și bugetul fiecărei zile, limitate în intervalul 0–1. Recuperarea aplică o penalizare atunci când zilele cu cel puțin două serii relevante pentru aceeași grupă sunt mai apropiate de 48 de ore. Este luată în considerare și trecerea dintre sfârșitul și începutul săptămânii. Acest indicator este o regulă simplificată a modelului, nu o evaluare individuală a recuperării fiziologice.

Potrivirea preferințelor este proporția exercițiilor preferate eligibile care apar în program; dacă nu există preferințe eligibile, componenta este 1. Potrivirea nivelului este media, ponderată cu seriile, a valorii \(1-|L-L_i|/2\). Diferitele normalizări nu transformă toate caracteristicile în aceeași mărime fizică. Ele creează o scară comună pentru o decizie multicriterială. Modificarea ponderilor ar schimba sensul comparației, motiv pentru care acestea sunt păstrate împreună cu configurația fiecărei rulări.

## 2.3 Simulated Annealing și acceptarea probabilistică

Implementarea SA pornește de la un program construit și reparat. La fiecare pas este generat un vecin și este evaluată diferența față de scorul stării curente. Pentru maximizare, o diferență nenegativă determină acceptarea candidatului. Dacă scorul scade, acceptarea depinde de temperatură și de o valoare pseudoaleatoare uniformă. Regula este exprimată în relația (2.6) [CITE:SA].

[EQ:2.6|P(\operatorname{accept})=\begin{cases}1,&\Delta\geq0,\\e^{\Delta/T},&\Delta<0.\end{cases}]

În relația (2.6), \(\Delta\) este scorul candidatului minus scorul curent, iar \(T\) este temperatura. Pentru o scădere de două puncte și temperatura 20, probabilitatea este aproximativ 0,905. La temperatura 2, aceeași scădere are probabilitatea aproximativ 0,368. Aceste valori sunt exemple de calcul ale regulii, nu rezultate atribuite unui profil de test. Rolul temperaturii este de a reduce treptat acceptarea deteriorărilor de aceeași mărime.

Răcirea geometrică folosește relația (2.7). Parametrii impliciți sunt temperatura inițială 20 și coeficientul 0,995. Temperatura minimă este 0,000001. Există și o limită a iterațiilor, dar în experimentele cu bugete mici oprirea este determinată în principal de numărul evaluărilor. Numărul de apeluri ale funcției obiectiv este controlat de clasa Search, nu estimat ulterior din lungimea buclei.

[EQ:2.7|T_{k+1}=\gamma T_k,\qquad 0<\gamma<1]

SA păstrează separat starea curentă și cel mai bun program valid evaluat. O deplasare acceptată către un scor inferior nu șterge rezultatul mai bun găsit anterior. Această separare este necesară pentru a înțelege istoricul căutării: seria scorului curent poate coborî, în timp ce seria celui mai bun scor valid nu poate scădea. Graficul utilizat în comparația experimentală prezintă a doua serie.

Parametrii și unitățile lor sunt sintetizate în tabelul 2.2. Valorile nu se interpretează ca temperaturi corporale ori recomandări sportive; ele controlează numai explorarea numerică.

[TABLE:sa-config]

Avantajul implementării este numărul redus de structuri suplimentare: starea curentă, rezultatul cel mai bun și generatorul aleator sunt suficiente pentru strategia de bază. Limita sa este sensibilitatea la vecinătate și la parametrii răcirii. Un buget redus poate fi consumat înainte ca temperatura să scadă semnificativ. Din acest motiv, un scor mai mic într-o rulare nu demonstrează că metoda nu poate găsi o soluție mai bună cu alt seed sau alt buget. Codul efectiv al metodei este inclus în Anexa A.

## 2.4 Tabu Search, memoria și aspirația

TS explorează mai mulți vecini ai programului curent și selectează candidatul admisibil cu scorul cel mai bun. Numărul implicit de vecini examinați într-o iterație este 20, dar poate fi redus în ultima iterație pentru a nu depăși bugetul comun. Astfel, 100 de evaluări nu înseamnă 100 de iterații TS. Sunt numărați candidații evaluați, inclusiv soluția inițială și vecinii analizați, nu numai deplasările efectiv alese [CITE:TS].

Memoria tabu folosește atributele tranziției dintre două programe. Sunt reprezentate prescripțiile asociate unei zile și familii de exerciții, precum și relațiile de ordine dintre familii. O modificare produce un set de atribute eliminate și unul de atribute adăugate. După alegerea unei deplasări, atributele vechi sunt memorate temporar, pentru a descuraja reconstruirea imediată a stării anterioare. Memoria nu este o simplă listă de identificatori de exerciții interzise definitiv.

Durata tabu implicită este 15 și este exprimată în iterațiile metodei. La memorare este stabilită expirarea, iar intrările expirate sunt eliminate. Cu o vecinătate de 20, o asemenea perioadă poate corespunde mai multor sute de evaluări potențiale, dar relația nu este fixă atunci când bugetul rămas limitează vecinătatea. De aceea, unitatea fiecărui parametru este precizată în configurare și în analiza rezultatelor.

Aspirația permite acceptarea unui candidat tabu dacă acesta este valid și depășește cel mai bun scor cunoscut înaintea evaluării sale. Regula evită situația în care memoria blochează o îmbunătățire importantă. Pentru egalități este utilizată reprezentarea canonică a programului, astfel încât alegerea să nu depindă de ordinea accidentală a unor mulțimi. În plus față de buget, implementarea are limite pentru numărul iterațiilor și pentru stagnare.

Metoda poate alege un vecin mai slab decât starea curentă atunci când acesta este cel mai bun candidat admisibil. Comportamentul este intenționat: explorarea nu este restrânsă la îmbunătățiri locale. La fel ca în SA, rezultatul global este păstrat separat de deplasarea curentă. Memoria suplimentară și evaluarea unei vecinătăți mai largi pot ajuta căutarea, dar nu oferă o garanție a optimului global. În raport, utilitatea lor este apreciată prin scorurile observate și variația dintre rulări, fără a transforma un rezultat local într-o afirmație generală despre toate instanțele.

Tabelul 2.3 precizează configurarea implicită a strategiei TS. Limitele mari ale iterațiilor și stagnării permit ca în experiment să domine bugetul comun al evaluărilor, iar memoria tabu să rămână un mecanism de selecție, nu criteriul principal de oprire.

[TABLE:ts-config]

## 2.5 Ant Colony Optimization și construirea probabilistică

ACO construiește programe prin alegeri succesive. Pentru fiecare decizie există candidați compatibili și valori euristice care exprimă utilitatea lor în starea parțială. Feromonul reține experiența acumulată de colonie. În GetFit, cheile sale includ ziua și, pentru prescripții, poziția și reprezentarea canonică a opțiunii. Sunt folosite și urme pentru alegerea zilelor, atunci când profilul oferă mai multe zile decât frecvența solicitată [CITE:ACO].

Probabilitatea de selecție este prezentată în relația (2.8). Influența feromonului este controlată de \(\alpha\), iar influența euristicii de \(\beta\). Valorile implicite sunt 1 și 2. O euristică favorabilă poate orienta decizia încă de la început, înainte ca urmele de feromon să se diferențieze.

[EQ:2.8|p_i=\frac{\tau_i^{\alpha}\eta_i^{\beta}}{\sum_j\tau_j^{\alpha}\eta_j^{\beta}}]

În relația (2.8), \(\tau_i\) este feromonul candidatului, iar \(\eta_i\) este valoarea sa euristică. Implementarea calculează logaritmii ponderați și scade valoarea maximă înaintea exponentierii. Această transformare păstrează probabilitățile relative și reduce riscul unor valori numerice foarte mari sau foarte mici. Selecția finală folosește generatorul propriu al rulării.

Colonia implicită are zece furnici. Fiecare furnică produce un program, apoi se aplică repararea și evaluarea comune. Numai programele valide depun feromon. După o iterație, valorile existente sunt înmulțite cu 0,8, deoarece rata de evaporare este 0,2. Feromonul nu poate scădea sub 0,01 și este plafonat la 10 după depunere. Cantitatea depusă depinde de scor prin termenul \(q(0,01+Q/100)\), unde \(q\) este 1 în configurația implicită.

Construcția repetată este o diferență practică față de deplasările locale din SA și TS. ACO poate produce din nou un program întreg la fiecare evaluare, ceea ce implică enumerarea opțiunilor și selecții probabilistice pentru mai multe poziții. Un buget egal al funcției obiectiv nu garantează astfel un timp egal. Costul construirii și al actualizării feromonilor trebuie măsurat împreună cu evaluarea, nu ignorat în interpretare.

Urmele de feromon pot întări alegeri utile, dar pot concentra și căutarea pe combinații întâlnite devreme. Evaporarea limitează persistența lor, fără a garanta diversitate perfectă ori un optim global. Rezultatul ACO este, ca în celelalte metode, cel mai bun candidat valid evaluat. Parametrii, seed-ul și bugetul sunt păstrați în fișierul rezultat pentru a permite repetarea și verificarea fiecărei rulări.

Parametrii ACO sunt prezentați în tabelul 2.4. O iterație produce cel mult zece evaluări în configurația implicită; dacă bugetul rămas este mai mic, ultima colonie este redusă corespunzător.

[TABLE:aco-config]

## 2.6 Comparabilitatea căutării și interpretarea convergenței

Clasa Search gestionează bugetul comun. Fiecare apel controlat al funcției obiectiv incrementează contorul o singură dată și adaugă un punct în istoric. Sunt păstrate scorul curent, cel mai bun scor valid și numărul încălcărilor. Dacă nu a fost încă evaluat niciun program valid, cea mai bună valoare rămâne absentă; nu este înlocuită cu un zero care ar putea fi confundat cu un rezultat valid.

Regula pentru istoricul celui mai bun rezultat este exprimată în relația (2.9), pentru evaluările la care există cel puțin o soluție validă. Ea explică de ce o curbă de convergență de acest tip urcă sau rămâne constantă, chiar dacă algoritmul încearcă și soluții mai slabe.

[EQ:2.9|R_k=\max\{Q(x_i)\mid 1\leq i\leq k,\ V(x_i)=\varnothing\}]

În relația (2.9), \(R_k\) este cel mai bun scor valid după evaluarea \(k\). O porțiune orizontală arată că nu a fost găsită o îmbunătățire a acestei valori în intervalul respectiv. Ea nu demonstrează că algoritmul nu a lucrat și nici că toate programele evaluate au fost identice. Pentru studierea acceptării unor deteriorări ar trebui analizată și seria current_score din fișierul brut.

Un seed controlează generatorul pseudoaleator propriu al unei rulări. Repetabilitatea necesită și aceeași instanță a problemei, aceleași ponderi și aceeași configurație. Documentația Python precizează rolul stării generatorului și distincția dintre pseudoaleator și aleatorul criptografic [CITE:RANDOM]. În GetFit, generatorul pentru căutare nu este folosit la protejarea PIN-ului; operațiile criptografice ale aplicației utilizează Web Crypto.

Pentru un buget \(B\), toate metodele efectuează cel mult \(B\) evaluări controlate, însă activitățile dintre evaluări diferă. SA construiește vecini, TS gestionează tranziții și memoria, iar ACO reconstruiește programe și actualizează urme. O expresie de complexitate care ar reduce toate metodele la simplul număr al exercițiilor ar ascunde aceste costuri. Analiza experimentală raportează separat scorul, timpul și memoria Python, în condițiile aceluiași protocol de rulare.

Amprenta problemei include profilul, ponderile, catalogul și versiunea scorului. Agregarea refuză loturi cu amprente diferite, bugete incompatibile, perechi algoritm–seed duplicate sau seturi diferite de seed-uri între metode. Această verificare împiedică obținerea unei medii aparent favorabile din rulări care nu descriu aceeași comparație. Fișierele brute rămân parte a materialelor de verificare, alături de tabelele sintetice din capitolul experimental.

Contextul configurării trebuie precizat separat de mecanismul metodei. Modelul general AlgorithmConfig are un buget implicit de 250, utilitarul pentru benchmark are implicit 100, iar fluxul simplificat al aplicației transmite explicit 60. În cercetare, bugetul este întotdeauna specificat în comandă și salvat în manifest. Astfel, o valoare implicită dintr-un alt punct al programului nu poate modifica în mod tacit condițiile comparației.

# 3 PROIECTAREA ȘI IMPLEMENTAREA APLICAȚIEI

Implementarea curentă separă interfața, motorul de calcul și persistența. Această organizare permite reutilizarea algoritmilor Python și păstrarea unui singur set de pagini pentru cele două platforme. Capitolul urmărește fluxul concret al datelor: de la profil și selecția programului, la stocare, jurnal și recomandare. Descrierea privește versiunea locală 1.1.1, nu arhitectura cu server a variantei inițiale din depozit.

## 3.1 Arhitectura locală și separarea responsabilităților

Interfața este realizată din fișiere HTML, CSS și module JavaScript. În Windows, aceste fișiere sunt deschise într-o fereastră Electron, la o origine locală de tip getfit://app. Pe Android, un client WebView interceptează cererile către originea virtuală appassets.androidplatform.net și livrează fișierele din activele pachetului. Adresa are forma unei origini HTTPS pentru compatibilitatea API-urilor browserului, dar nu reprezintă un server extern al aplicației.

Motorul este încărcat de engine-worker.js. Acesta inițializează Pyodide, încarcă dependența Pydantic și reconstruiește fișierele Python din pachetul engine.json. Cererile sunt serializate în JSON, procesate de funcția handle și returnate cu identificatorul operației. Interfața poate astfel asocia răspunsul cu acțiunea inițiată, fără a executa direct căutarea în firul de afișare. Mecanismul urmează modelul de comunicare prin mesaje pentru un worker Pyodide [CITE:PYODIDE].

Figura 3.1 prezintă componentele principale și direcția schimbului de date. Persistența este gestionată de modulul storage.mjs, separat de mesajele către motor. Algoritmii nu accesează direct IndexedDB, iar modulul de stocare nu decide calitatea unui program de antrenament.

[FIG:architecture|3.1|Arhitectura locală a versiunii GetFit 1.1.1]

Separarea responsabilităților reduce dependențele. Modelele, catalogul, restricțiile și metodele de optimizare se află în getfit/, în timp ce adaptorul de dispozitiv oferă acțiuni precum generate, start, log, propose și accept. Biblioteca de rețete și selecția meniurilor sunt gestionate în JavaScript. Această alegere reflectă implementarea efectivă: optimizarea antrenamentelor folosește cele trei metaeuristici, iar meniurile folosesc un clasament euristic distinct.

În mediul WebAssembly nu sunt disponibile aceleași măsurători de proces ca în CPython. La construirea pachetului sunt eliminate instrumentarea tracemalloc și citirile RSS din clasa de bază, în timp ce căutarea și validarea sunt păstrate. Valorile zero ale acestor câmpuri în varianta de dispozitiv nu semnifică un consum nul de memorie. Experimentul din capitolul următor măsoară nucleul în CPython și precizează această diferență.

Implementarea Windows dezactivează integrarea Node în pagină, activează izolarea contextului și refuză navigarea externă. Documentația Electron explică rolul acestor mecanisme și necesitatea controlării conținutului încărcat [CITE:ELECTRON]. Pe Android, pachetul nu solicită permisiunea INTERNET. Aceste decizii sprijină funcționarea locală; ele nu sunt prezentate drept rezultat al unui audit complet de securitate.

## 3.2 Modelul datelor și persistența criptată

Datele versiunii locale sunt păstrate în baza IndexedDB getfit-device-v1, în colecția profiles. IndexedDB oferă stocare structurată și tranzacții în contextul originii aplicației [CITE:INDEXEDDB]. Nu există în această versiune tabele SQL separate pentru fiecare antrenament. Înregistrarea persistentă a unui profil conține metadate vizibile și un document criptat care include starea aplicației.

În figura 3.2 sunt separate învelișul persistent și conținutul decriptat al sesiunii. Identificatorul, numele, momentul actualizării, salt-ul, numărul iterațiilor, revizia și informațiile necesare decriptării apar în înregistrarea IndexedDB. În interiorul documentului protejat se află profilul sportiv, programele, programul activ, preferințele alimentare, meniul și versiunile păstrate.

[FIG:data-model|3.2|Înregistrarea IndexedDB și structura logică a datelor profilului]

Cheia este derivată din PIN prin PBKDF2 cu SHA-256, folosind un salt aleator și 310.000 de iterații. Criptarea utilizează AES-GCM cu o cheie de 256 de biți și un vector de inițializare nou la fiecare salvare. Identificatorul profilului este inclus ca informație suplimentară autentificată. Aceste primitive sunt oferite de Web Crypto, iar aplicația utilizează implementarea browserului, fără a rescrie algoritmii criptografici [CITE:CRYPTO].

Un PIN de șase cifre are numai un milion de combinații posibile. Dimensiunea cheii AES nu transformă acest PIN într-o parolă cu entropie mare. Aplicația temporizează încercările greșite, dar o copie a datelor poate fi atacată în afara fluxului normal al interfeței. În plus, numele profilului rămâne vizibil pentru alegerea contului local. Protecția dispozitivului și păstrarea sigură a copiilor rămân importante, iar lucrarea nu susține imposibilitatea unui atac asupra datelor.

Salvarea folosește un număr de revizie. În aceeași tranzacție este verificată revizia curentă, iar o sesiune care încearcă să scrie peste o versiune mai nouă este refuzată. Limita celor patru profiluri este de asemenea verificată tranzacțional. Schimbarea PIN-ului generează un salt și o cheie noi; copiile exportate anterior continuă să necesite PIN-ul cu care au fost create.

Programele conțin opt săptămâni, jurnale, feedback și istoric. Fiecare înregistrare de antrenament păstrează și prescripția originală a zilei. Astfel, după acceptarea unei modificări, rezultatul efectuat poate fi interpretat în raport cu programul care exista atunci. Varianta web veche din depozit utilizează SQLite; importul ei este o operație de migrare, nu o dovadă că profilurile actuale se află în fișierul getfit.db.

## 3.3 Generarea variantelor și organizarea programului

Fluxul de generare începe cu validarea profilului. Dacă sunt oferite mai multe zile decât frecvența, o selecție a zilelor este realizată înaintea celor trei variante, iar disponibilitatea este fixată pentru acel set. În acest fel, variantele prezentate utilizatorului au același orar, nu programe care diferă prin schimbarea zilelor. Diferențele urmărite privesc exercițiile și combinațiile lor.

Funcția generate_choices apelează cele trei optimizatoare cu un buget de 60 de evaluări pentru fiecare. Aceasta este configurația efectivă a fluxului simplificat, distinctă de bugetele folosite pentru cercetarea experimentală. Prezentarea a trei variante nu înseamnă că utilizatorul trebuie să aleagă un algoritm. Denumirile SA, TS și ACO nu sunt expuse în ecranul curent de alegere.

După optimizare se verifică semnătura programelor. Ea conține zilele și identificatorii exercițiilor, sortați în interiorul zilei, astfel încât o simplă schimbare a ordinii să nu fie confundată cu o variantă nouă. Dacă un rezultat lipsește sau repetă o combinație deja utilizată, este încercată construcția unor candidați suplimentari, până la o limită de 100 de încercări. Dacă nu pot fi obținute trei variante valide și distincte, aplicația afișează o explicație și solicită revizuirea profilului.

Figura 3.3 urmărește această succesiune. Etapa de diferențiere este relevantă pentru interpretarea cercetării: o variantă prezentată în interfață poate proveni din construcția suplimentară, nu exclusiv din cel mai bun rezultat al optimizatorului. Din acest motiv, experimentul comparativ utilizează rezultatele directe ale serviciului generate, înaintea diferențierii pentru interfață.

[FIG:generation|3.3|Fluxul de generare, diferențiere și alegere a programului]

La alegere, programul este creat cu versiunea 1 și cu data de început. Cele opt săptămâni conțin inițial structura selectată și câmpuri goale pentru greutățile orientative. Utilizatorul deschide săptămâna și ziua, vede încălzirea, seriile, repetările sau secundele și pauzele. Instrucțiunile pot fi extinse pentru fiecare exercițiu. Greutățile de lucru nu sunt inventate din vârstă sau din nivel; ele sunt completate în jurnal și pot deveni ulterior baza unei recomandări.

Capturile din figura D.1, prezentate în Anexa D, ilustrează ecranul de alegere și programul păstrat. Acestea provin din aplicația executată în Chromium cu un profil fictiv, pentru documentarea interfeței. Ele nu reprezintă măsurători făcute pe un participant și nu sunt folosite la calculul statisticilor comparative.

## 3.4 Jurnalul și recomandările acceptate de utilizator

Jurnalul păstrează data, durata și informațiile fiecărui exercițiu. Pentru o serie se înregistrează repetări sau secunde și, unde este permis, greutatea externă. Dificultatea este exprimată pe scara 1–10. Greutatea corporală este un câmp separat și opțional. Modelele de intrare verifică exercițiul, unitatea, limitele valorilor și consistența dintre marcarea unei omisiuni și seriile efectuate.

Aplicația nu permite înregistrarea repetată a aceleiași zile programate. Setul exercițiilor trebuie să coincidă cu cel al zilei, iar data trebuie să fie între ziua programată și data curentă. O prescripție fără echipament nu acceptă o greutate externă pozitivă. Fiecare jurnal include versiunea programului și un instantaneu al prescripției. Aceste controale reduc ambiguitatea datelor folosite pentru adaptare.

Recomandările de dificultate sunt analizate după cel puțin trei antrenamente ale versiunii curente. Sunt examinate cel mult ultimele 12 înregistrări, iar pentru un exercițiu sunt necesare observații repetate. Se folosesc ultimele cel mult trei observații disponibile pentru acel exercițiu. Dificultatea medie de cel puțin 8 conduce către reducere. O medie de cel mult 6 poate conduce către un progres mic numai dacă seriile și cantitățile cerute au fost finalizate. În celelalte cazuri nu este forțată o modificare.

Pentru o încărcare externă pozitivă, reducerea folosește 90% din media greutăților ultimului eșantion, iar progresul folosește 102,5%. În lipsa unei asemenea încărcări sunt căutate prescripții discrete apropiate, apoi este verificată din nou validitatea zilei. Feedbackul săptămânal care indică volum prea greu sau neîncadrare în timp poate orienta recomandarea către reducere. Coeficienții sunt reguli ale implementării; nu sunt rezultatul unei validări clinice a aplicației.

Figura 3.4 prezintă stările recomandării și condițiile de acceptare. O propunere conține versiunea de bază, amprenta profilului și amprenta dovezilor. Dacă între propunere și acceptare datele se schimbă, confirmarea este refuzată și trebuie solicitată o recomandare actualizată. Nu este acceptată nici aplicarea într-o săptămână care a început deja.

[FIG:adaptation|3.4|Propunerea și acceptarea unei ajustări pentru săptămânile viitoare]

În exemplul fictiv documentat în figura D.2 din Anexa D, trei înregistrări cu dificultate 9/10 și încărcare de 20 kg conduc la propunerea de 18 kg. Recomandarea indică motivul și se aplică după acceptare, dintr-o săptămână viitoare. Se păstrează jurnalele și versiunea anterioară. Exemplul demonstrează traseul programului, fără a prezenta o persoană reală care ar fi parcurs acele antrenamente.

## 3.5 Catalogul de rețete și generarea meniurilor

Modulul de alimentație utilizează 78 de rețete cu fotografii, ingrediente, preparare, timp și calorii aproximative. Datele provin din documentul Rețete fitness, furnizat pentru proiect, și sunt importate în recipes.json, împreună cu imaginile locale. Nu sunt generate în aplicație valori pentru proteine, lipide sau glucide care nu există în materialul sursă [CITE:RECIPES].

Selecția începe prin filtrarea stilului alimentar, a obiectivului și a termenilor de ingrediente excluse. Textul este normalizat pentru a reduce diferențele produse de diacritice și litere mari. Potrivirea excluderilor este bazată pe căutare de subșiruri în nume și ingrediente. Ea poate exclude și o expresie care conține termenul într-un context diferit; nu realizează o analiză semantică a alergenilor. De exemplu, un termen general poate apărea și în denumirea unui substitut vegetal.

Pentru fiecare zi sunt selectate trei mese. Micul dejun este ales dintr-un subset explicit al catalogului, iar celelalte mese din preparatele principale. În aceeași zi nu se repetă identificatorul unei rețete. Între zile, repetarea nu este interzisă absolut, ci este penalizată prin numărul utilizărilor precedente. Un termen aleator mic oferă variație, iar variantele folosesc seed-uri decalate. În subseturi foarte mici nu trebuie dedusă o garanție matematică a diferenței dintre toate meniurile posibile.

Dacă utilizatorul introduce un reper caloric, clasamentul folosește apropierea de părți ale acestui reper: 25% pentru micul dejun, 40% pentru prânz și 35% pentru cină. Porțiile nu sunt scalate pentru a atinge exact totalul. Dacă nu există reper, prânzul unei zile de antrenament favorizează relativ preparatele mai consistente dintre cele compatibile. Zilele sunt determinate din programul ales și din versiunea săptămânii, nu dintr-un calendar de fitness independent.

Sunt oferite trei propuneri săptămânale, iar alegerea uneia o salvează în profil. Înlocuirea unei mese este limitată la rețete compatibile și păstrează meniul precedent în istoric. Nu este calculat un necesar energetic personal din exerciții și nu sunt estimate calorii consumate în antrenament. Aceste delimitări sunt importante deoarece un total afișat din rețete nu trebuie confundat cu o recomandare medicală de aport zilnic.

Figura D.3 din Anexa D prezintă un meniu și deschiderea unei rețete. Fotografia și informațiile sunt păstrate în pachet, astfel încât funcția să poată fi folosită fără descărcări în timpul utilizării. Cantitățile și instrucțiunile vizibile coincid cu materialul importat, iar caloriile sunt marcate ca aproximative pentru porția descrisă.

## 3.6 Interfața și integrarea pentru Windows și Android

Interfața păstrează o identitate comună: numele GetFit, monograma GF și paleta bleu, antracit, alb și gri închis. Antetul oferă acces la paginile principale, iar tema activă este indicată prin pictograma corespunzătoare. În versiunea analizată, pornirea include o animație scurtă a identității, urmată de accesul la profil. Animația nu este repetată la fiecare schimbare de pagină sau profil.

Pe ecrane mici, meniul este un panou care intră din dreapta. Fundalul paginii este atenuat, iar închiderea poate fi realizată prin alegerea unei opțiuni, prin buton, prin atingerea fundalului sau prin acțiunile de navigare acceptate de platformă. Interfața tratează și prefers-reduced-motion, astfel încât mișcarea să nu fie obligatorie pentru accesarea conținutului. Preferința este definită în specificația Media Queries și este verificată în stilurile aplicației [CITE:MOTION].

În Windows este folosit Electron. Originea locală este înregistrată cu proprietățile necesare pentru module, fetch local și stocare. Navigarea către conținut extern și ferestrele noi sunt refuzate. Este activată o singură instanță principală, iar o pornire secundară aduce în față fereastra existentă. Corecția pentru cache dezactivează cache-ul HTTP pe disc și cel al shaderelor, fără a muta stocarea profilurilor sau a șterge IndexedDB.

Pe Android este implementată o activitate Java care configurează WebView și livrează activele locale prin WebViewClient. WebView este componenta Android care afișează conținut web în interiorul aplicației [CITE:ANDROID]. Accesul general la fișiere este restrâns, cererile către alte origini sunt refuzate, iar pachetul nu declară permisiunea INTERNET. O punte separată este folosită pentru exportul copiei, prin selectorul de documente al sistemului. Datele din profil nu sunt transformate într-un serviciu online prin simpla utilizare a unei origini cu aspect HTTPS.

Construirea pachetelor include verificarea integrității runtime-urilor și inventarierea activelor. Varianta Android are identificatorul ro.getfit.app, versiunea 1.1.1 și codul 5; cerința minimă este API 26. Windows utilizează runtime-ul Electron inclus în distribuție. Pregătirea inițială a pachetelor poate necesita Internet, însă utilizarea funcțiilor principale nu depinde de un server GetFit. Această distincție separă distribuirea aplicației de execuția sa pe dispozitiv.

Există limite practice care trebuie păstrate în documentare. Un WebView actualizat este necesar pentru WebAssembly și API-urile utilizate. Construcția în Linux și testarea în Chromium nu înlocuiesc o matrice completă de probe pe telefoane și calculatoare fizice. Lucrarea prezintă integrarea implementată și testele efectiv executate, fără a transforma existența unui APK sau a unui executabil într-o garanție universală de compatibilitate.

Organizarea surselor este sintetizată în tabelul 3.1. Separarea dintre pachetul comun, adaptor și active permite localizarea funcției descrise în raport și verificarea sa în codul livrat.

[TABLE:modules]

# 4 VERIFICAREA ȘI ANALIZA REZULTATELOR

Verificarea urmărește două întrebări diferite. Prima privește corectitudinea funcțiilor aplicației: validarea profilului, jurnalul, persistența și recomandările. A doua privește comportamentul metodelor de căutare la intrări și bugete controlate. Rezultatele celor două verificări nu sunt interschimbabile. Trecerea unui test funcțional nu demonstrează obținerea unui optim global, iar un scor bun nu dovedește singur că toate operațiile interfeței sunt corecte.

## 4.1 Mediul experimental și protocolul de măsurare

Experimentele sunt executate cu nucleul Python din depozit, prin utilitarul scripts.run_benchmarks. Pentru fiecare pereche algoritm–seed este pornit un proces nou, iar metodele nu sunt rulate în paralel. Ordinea lor este rotită între seed-uri. Profilurile, configurația, versiunile principalelor dependențe și amprenta codului sunt salvate în manifest. Mediul este Linux în infrastructura cloud de lucru; caracteristicile efectiv observate sunt sintetizate în tabelul 4.1.

[TABLE:environment]

Timpul este măsurat cu perf_counter în regiunea instrumentată a optimizatorului. El nu include toate operațiile de pornire ale aplicației și nu este o măsurare a latenței pe telefon. Memoria de vârf este cea a alocărilor urmărite de tracemalloc. Documentația instrumentului precizează că acesta urmărește alocări Python și introduce propriul cost de instrumentare [CITE:MEMORY]. Valorile RSS inițială și finală sunt instantanee ale procesului și nu sunt confundate cu un vârf RSS.

Catalogul, ponderile și funcția de scor rămân neschimbate. Pentru fiecare profil de bază sunt folosite zece seed-uri consecutive, 7000–7009, fiecare evaluat prin toate cele trei metode. Bugetul principal este 100. Studiul suplimentar al bugetului utilizează același subset de cinci seed-uri, 7000–7004, pentru 30, 60 și 100 de evaluări. Folosirea aceluiași subset evită comparația accidentală dintre medii calculate pe seturi diferite de seed-uri.

Profilurile sunt prezentate în tabelul 4.2. P1 descrie un începător fără echipament; P2 oferă un spațiu mai larg de echipament și zile; P3 introduce restricții și un buget de timp mai mic. Acestea sunt scenarii software sintetice, construite pentru verificarea căutării. Nu provin dintr-un studiu cu participanți și nu permit concluzii privind progresul fiziologic al unor persoane.

[TABLE:profiles]

Sunt raportate scorul minim, media, maximul, mediana și abaterea standard a eșantionului. O rulare intră în comparația principală numai dacă are un program valid și consumă bugetul cerut. Proporția rezultatelor valide este păstrată distinct. Timpul și memoria sunt interpretate ca măsurători ale acestei implementări, în mediul și cu instrumentarea precizate. Valorile de scor sunt reproductibile în condițiile definite; timpii reali pot varia într-un mediu partajat.

## 4.2 Comparația scorurilor pentru cele trei profiluri

Rezultatele sunt grupate pe profil, deoarece amprentele problemei diferă. Un scor din P1 nu este tratat drept măsurare repetată a aceleiași instanțe cu un scor din P2. În fiecare grup, tabelul și graficul sunt construite din același fișier de rulări. Graficul arată media și intervalul minim–maxim, împreună cu punctele rulărilor individuale. Intervalul nu este un interval de încredere și nu descrie variația rezultatelor sportive ale utilizatorilor.

[RESULTS:overview]

[EXPERIMENT:P1]

[EXPERIMENT:P2]

[EXPERIMENT:P3]

Diferențele de medie trebuie privite împreună cu dispersia. Dacă intervalele se suprapun, o metodă cu media mai mare nu este obligatoriu mai bună pentru orice seed. În plus, trei profiluri nu acoperă toate combinațiile admise de model. Comparația oferă dovezi pentru scenariile definite, nu un clasament universal al metaeuristicilor. Seturile de rezultate brute și seed-urile sunt incluse în materialele de verificare.

## 4.3 Convergența și influența bugetului

Convergența este analizată pe profilul P2, pentru bugetul 100. Pentru fiecare număr de evaluare se calculează mediana celor zece istorice ale celui mai bun scor valid. Tabelul 4.6 prezintă repere ale aceleiași serii, iar figura 4.4 utilizează istoricul complet. O linie orizontală între două evaluări nu înseamnă că metoda a încetat să construiască sau să verifice programe.

[EXPERIMENT:convergence]

Faptul că această mediană nu scade rezultă din definiția seriei. Nu este o dovadă că starea curentă din SA sau TS ar avea aceeași proprietate. Istoricul păstrează ambele valori, ceea ce permite verificarea distincției. Pentru perioadele fără îmbunătățire, analiza nu atribuie în mod automat cauza unei blocări într-un optim global; poate fi vorba despre limitele vecinătății, ale bugetului sau despre regiunea explorată pentru seed-ul respectiv.

Influența bugetului este prezentată în tabelul 4.7 și în figura 4.5. Sunt folosite cinci seed-uri comune, inclusiv pentru subsetul extras din lotul P2 cu buget 100. Valorile pentru 60 de evaluări sunt relevante pentru bugetul transmis în fluxul curent al aplicației, dar experimentul rămâne o măsurare CPython a optimizatorului direct. Generarea interactivă mai include alegerea unui orar comun și diferențierea celor trei variante.

[EXPERIMENT:sensitivity]

[RESULTS:budget]

Un buget mai mare oferă mai multe oportunități de îmbunătățire, fără a impune o creștere a scorului pentru fiecare rulare. Cel mai bun scor al aceleiași traiectorii nu poate scădea, dar rulări relansate trebuie comparate după seed și configurație. În cazul ACO, dimensiunea ultimei colonii și momentele actualizării feromonilor depind de bugetul rămas. Aceste detalii justifică păstrarea configurației complete, nu doar a unui număr total de evaluări într-un tabel.

## 4.4 Costul calculului și verificarea funcțională

Tabelul 4.8 și figura 4.6 prezintă timpul și vârful alocărilor Python pentru P2, pe aceleași zece seed-uri și buget 100. Unitățile sunt secunde și KiB, unde un KiB reprezintă 1024 de octeți. Fișierul brut păstrează memoria în octeți. Procesul, runtime-ul grafic și stocarea browserului nu sunt cuprinse în valoarea de vârf a alocărilor urmărite de tracemalloc.

[EXPERIMENT:resources]

[RESULTS:resources]

Instrumentarea are un efect asupra timpului, mai ales când o metodă produce și compară multe obiecte. Rezultatele nu trebuie convertite direct într-un timp promis pentru aplicația Android sau Windows. Pentru o asemenea estimare ar fi necesare măsurări separate, fără trasarea alocărilor și pe dispozitivele țintă. În cadrul lucrării, timpul instrumentat este util pentru a identifica diferențe de cost și posibile direcții de optimizare ale implementării.

Verificarea funcțională a fost executată separat, prin suita existentă. Au trecut 112 teste Python și șapte teste Node.js. Distribuția testelor Python este prezentată în tabelul 4.9. Numărul include atât nucleul comun și versiunea locală, cât și verificări ale implementării web și ale migrării. El nu este prezentat drept acoperire de 100% a codului sau drept număr de funcționalități independente.

[TABLE:test-results]

Sunt verificate modele și restricții, comportamentul optimizatoarelor, programul și jurnalul, componentele de dispozitiv, interfața și transferul. Testul de browser pentru varianta locală execută motorul WebAssembly real într-un context controlat, cu activele livrate la originea locală de test. Succesul lui este o dovadă pentru traseul verificat, nu o certificare a tuturor versiunilor Android ori a tuturor configurațiilor Windows.

În exemplul de adaptare documentat în capitolul al treilea, condițiile de intrare sunt păstrate explicit: trei jurnale fictive ale aceleiași versiuni, dificultate 9/10 și o greutate de 20 kg pentru exercițiul urmărit. Rezultatul propus este 18 kg, prin regula de reducere cu 10%. Acceptarea produce o versiune nouă și păstrează prescripțiile și înregistrările precedente. Exemplul este un caz de integrare al regulii, nu un experiment medical și nici o măsurare de eficiență a unui antrenament.

## 4.5 Limite și direcții de dezvoltare

Prima limită este modelul simplificat al calității. Componentele scorului și țintele reprezintă reguli explicite, utile pentru compararea programelor, dar nu sunt validate clinic. Nu există o estimare a recuperării individuale, a consumului energetic sau a unei capacități maxime de efort. Stocarea unor date antropometrice nu implică utilizarea lor într-un asemenea calcul. O dezvoltare ulterioară ar necesita atât modelare suplimentară, cât și verificare adecvată în colaborare cu specialiști.

A doua limită privește evaluarea experimentală. Sunt studiate trei profiluri sintetice și un număr finit de seed-uri. Nu este calculat un optim exact pentru toate instanțele, astfel încât diferența dintre scorul obținut și optimul global nu este cunoscută. Intervalele minim–maxim și abaterile standard descriu numai loturile observate. Extinderea viitoare poate include mai multe niveluri de restricție și analize de sensibilitate ale ponderilor, menținând protocoale comparabile.

O direcție tehnică este reducerea costului construirii ACO și a reprezentărilor canonice repetate, fără schimbarea semnificației problemei. Sunt posibile și măsurări dedicate pentru inițializarea Pyodide, execuția workerului și persistența profilului. Aceste activități ar permite separarea latenței percepute de utilizator de costul strict al căutării. Optimizările de performanță trebuie validate prin aceleași teste și prin comparații ale rezultatelor, nu doar printr-un timp mai mic.

În interfață, pot fi extinse materialele de instruire pentru exerciții și accesibilitatea. Un set complet de animații demonstrative de calitate rămâne o direcție de dezvoltare și nu este presupus pentru toate cele 74 de exerciții. Pentru alimentație ar fi utilă o tratare mai exactă a ingredientelor și a alergenilor, precum și un model verificat al porțiilor. Valorile actuale sunt cele din document, iar un asemenea pas ar necesita date suplimentare, nu completarea lor automată prin presupuneri.

În privința datelor, sincronizarea între dispozitive și recuperarea online a accesului ar schimba arhitectura și modelul de protecție. Ele nu sunt funcții ale versiunii locale prezentate. O eventuală introducere ar necesita proiectarea autentificării și a transferului, păstrând controlul utilizatorului și posibilitatea exportului. Pentru versiunea actuală, o prioritate practică rămâne verificarea pe o matrice mai largă de dispozitive fizice și documentarea distribuției aplicației.

Prioritățile propuse sunt sintetizate în tabelul 4.10. Criteriile reprezintă verificări pentru dezvoltări viitoare, nu teste declarate deja trecute. Ele leagă fiecare extindere de o proprietate observabilă, pentru a evita transformarea unei idei de dezvoltare într-o funcție presupus existentă.

[TABLE:roadmap]

Ordinea propusă favorizează măsurarea și corectitudinea datelor înaintea extinderilor care schimbă arhitectura. Astfel, îmbunătățirea timpului de generare poate fi verificată pe profilurile deja păstrate, iar un catalog alimentar restructurat poate fi comparat cu cele 78 de înregistrări originale. Sincronizarea și recuperarea accesului ar necesita un proiect distinct al serviciilor și al conflictelor de versiune. Aceste direcții nu modifică rezultatele experimentale prezentate pentru versiunea actuală.

# CONCLUZII

Proiectul GetFit realizează un flux complet de organizare a antrenamentelor: definirea profilului, generarea unor variante compatibile, alegerea unui program, înregistrarea sesiunilor și acceptarea unor modificări explicate. Soluția utilizată de aplicație este verificată în raport cu restricții explicite, iar calitatea candidaților este comparată printr-un scor multicriterial comun. Această organizare păstrează distincte fezabilitatea, preferințele și comportamentul de explorare al algoritmului.

SA, TS și ACO au fost implementate pe aceeași reprezentare a programului, folosind catalogul și validatorul comune. Studiul a evidențiat necesitatea unui buget de evaluări pentru comparație: iterațiile celor trei metode nu au aceeași semnificație. A fost explicată și diferența dintre scorul curent și cel mai bun scor valid, astfel încât monotonia curbei de convergență să nu fie confundată cu interzicerea soluțiilor intermediare mai slabe.

[RESULTS:conclusion]

Arhitectura locală permite utilizarea acelorași pagini în Windows și Android, cu execuția Python prin WebAssembly. Profilurile sunt păstrate în IndexedDB, cu conținut criptat, iar jurnalul conservă prescripția originală și versiunea programului. Recomandările sunt condiționate de observații repetate și sunt verificate din nou la acceptare. O schimbare de date între propunere și confirmare nu este ignorată, ci determină solicitarea unei recomandări actualizate.

Modulul de alimentație completează aplicația prin 78 de rețete și propuneri săptămânale legate de program. Filtrarea și clasamentul au fost descrise în forma lor efectivă, inclusiv limitele excluderilor textuale și ale reperului caloric. Aplicația nu este prezentată drept sistem medical, iar scorul nu este transformat într-o promisiune de rezultate fizice. Această delimitare face posibilă evaluarea proiectului ca soluție software funcțională și verificabilă.

Obiectivele principale sunt susținute de implementare, testele executate și rezultatele păstrate. Direcțiile viitoare privesc măsurarea performanței pe dispozitive, extinderea materialelor pentru exerciții și îmbunătățirea modelelor de date. Dezvoltările propuse sunt separate de funcțiile livrate, astfel încât raportul să descrie fidel stadiul actual al proiectului și să ofere o bază clară pentru continuarea sa.
