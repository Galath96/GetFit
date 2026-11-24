---
title: "GetFit — film exportat"
date: 2026-11-25
status: exportat
language: ro
tags: [getfit, video]
---

# Film exportat — 02:00

Livrabile în `/workspace/artifacts`:

- `GetFit-prezentare-2-minute.mp4` — film complet, H.264/AAC, 1920 × 1080, 60 fps, 7.200 cadre, exact 120 s.
- `GetFit-montaj-editabil.zip` — scripturi Python, montaj JSON, imagini reale din aplicație, fragmente video, fonturi și instrucțiuni de reexportare.

## Ce este prezentat

Tranziția aprobată, profil și PIN, preferințe, trei programe, opt săptămâni, exerciții și instrucțiuni, jurnal cu serii/repetări/greutate/dificultate, recomandare și acceptare, meniuri și rețetă completă.

Exemplul Jason folosește date fictive, într-un profil separat de capturare. Motorul real recomandă reducerea de la 20 la 18 kg după trei înregistrări cu dificultate 9/10. Acceptarea actualizează programul viitor. Capturile și acțiunile provin din interfața reală.

## Verificări

- Numărare completă a cadrelor video cu FFprobe: 7.200, fără erori raportate.
- Durată container: 120,000 s; video H.264, audio AAC.
- Revizuire vizuală a cadrelor din intro, variante, jurnal, recomandare, plan actualizat, alimentație și final.
- Integritatea arhivei ZIP verificată.
- Previzualizarea proiectului portabil a randat toate cele 38 de cadre de montaj.
- Scripturile Python trec verificarea de compilare.

## Muzică

Exportul conține efecte sonore. Poker Face nu este inclusă: fișierul melodiei nu a fost primit. Pentru adăugare, folosește `add_music.py` din proiectul editabil; imaginea nu trebuie randată din nou.
