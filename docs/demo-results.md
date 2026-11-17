# Rezultatele demonstrației inițiale

Experiment efectiv executat în mediul cloud: profil implicit, începător, condiție generală, fără echipament, 3 zile × 45 minute. Seed-uri 1000–1002, buget 100 evaluări/algoritm/rulare, procese separate.

**9 din 9 rulări au produs planuri valide și au consumat exact 100 de evaluări.**

| Algoritm | Scor mediu | Scor maxim | Abatere standard | Timp mediu, s | Vârf memorie Python, KB |
| --- | ---: | ---: | ---: | ---: | ---: |
| SA | 87,403 | 88,802 | 1,253 | 0,635 | 190,5 |
| TS | 87,939 | 89,646 | 1,546 | 1,031 | 264,8 |
| ACO | 87,797 | 88,086 | 0,337 | 19,507 | 644,8 |

Timpul include tracemalloc. Memoria este vârful alocărilor Python, nu memoria totală a procesului. Valorile depind de mașină, profil, catalog și buget. Datele brute și manifestul sunt în `var/benchmarks/demo-smoke/` în instanța testată. Artefactele brute nu sunt versionate și nu sunt incluse automat în arhiva surselor. Refacerea lotului:

```bash
uv run python -m scripts.run_benchmarks --runs 3 --budget 100
```

În acest lot mic scorurile sunt apropiate, iar ACO are un cost de construcție mai mare. Trei rulări pe un singur profil nu permit un clasament general. Experimentele finale de 30 de seed-uri pe scenarii multiple rămân de executat.

După acest lot s-a întărit repararea pentru cazuri marginale și s-au separat rutele web în module. Manifestul păstrează versiunea și starea checkout-ului de la rulare; tabelul de mai sus nu pretinde a fi un lot nou după fiecare modificare.
