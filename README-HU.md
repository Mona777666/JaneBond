# JaneBond v03 – Telekom Sales Szimulátor

> Másolat a v02-ről – továbbfejlesztéshez. A v02 változatlan maradt: `Desktop\JaneBond_v02`.

Pink felületű, **Ollama nélküli**, lokálisan futó telekom értékesítési tréning. 10 nehéz ügyfélprofil, érvelő agent, sales folyamat követés és automatikus teljesítményértékelés.

## Gyors indítás

### Egyszeri telepítés

| Komponens | Kell? |
|-----------|-------|
| **Python 3.12+** | Igen |
| Ollama | **Nem** |
| Docker | **Nem** |
| **Groq API** (opcionális) | Igen – valódi AI ügyfél, magyarul |
| Internet | `pip install` + Groq mód használatakor |

Asztali parancsikon:

```powershell
cd C:\Users\Lenovo\Desktop\JaneBond_v03
powershell -ExecutionPolicy Bypass -File scripts\create-shortcut-v03.ps1
```

### Napi használat

**Dupla kattintás:** `JaneBond v03 inditasa` parancsikon vagy `scripts\start-janebond-v03.bat`

- Böngésző: **http://localhost:8002** (v1: 8000, v02: 8001)
- Bezárás: `Ctrl+C` a fekete ablakban

## Groq API – AI ügyfél (magyar)

Ha **természetesebb, kontextus-érzékeny párbeszédet** szeretnél, kapcsold be a Groq-ot:

1. Regisztráció: [console.groq.com](https://console.groq.com) → API kulcs
2. Másold a `groq.env.example` fájlt **`groq.env`** néven a projekt gyökerébe
3. Töltsd ki:
   ```
   GROQ_API_KEY=gsk_...
   GROQ_MODEL=llama-3.3-70b-versatile
   CHAT_MODE=groq
   ```
4. Indítsd újra: `scripts\start-janebond-v02.bat`

A rendszer átadja a Groq-nak:
- a perszóna **system promptját** (név, személyiség, kifogások)
- a **teljes beszélgetés előzményeket** (te = user/sales, ügyfél = assistant)
- **magyar nyelvi szabályt** (kizárólag magyar válasz)

`CHAT_MODE=simulate` esetén a beépített szabályalapú szimulátor fut (Groq nélkül, offline).

## Ügyfél-agent viselkedés (v2.2)

- **Te kezdeményezed** a beszélgetést – az ügyfél csak reagál
- Első üzenetre: gyanakvó / rövid / elutasító (pl. „Honnan van a számom?”)
- Minden válasz **közvetlenül az utolsó sales üzenetre** épül (intent-alapú)
- **Kötelező validáció**: a válasz visszhangozza a sales konkrét elemét (pl. „9990 Ft”, „korlátlan”)
- **Ismétlés tiltás**: nem mondja újra ugyanazt; ismétlődő pitchnél mélyít vagy új kifogásra vált
- Homályos ajánlat → kérdés; ár → szkeptikus reakció; fokozatos nyitás jó sales esetén
- Max **1–3 mondat** chat stílusban

## Használat

1. Válassz egy **nehéz** ügyfélprofilt (10 db)
2. Beszélgess **eladóként** a chat ablakban (te írod az első üzenetet)
3. Figyeld a **sales fázis sávot** a chat felett
4. Ha elakadsz: **Eladó javaslat** gomb
5. Ha kész: **Befejezés és értékelés** → 10 kategória + mérőszámok + összegzés

## 10 nehéz perszóna

| Perszóna | Szerep | Fő kihívás |
|----------|--------|------------|
| Gamer Gergő | Hardcore gamer | Ping, lag |
| Panaszos Péter | Elégedetlen előfizető | Rossz support |
| Analitikus Annamária | Pénzügyi vezető | TCO, SLA, flotta |
| Hűségű Helga | Hosszú szerződéses | Nem akar váltani |
| Technofób Tibor | Idős ügyfél | Nem érti a csomagokat |
| Versenyző Viktor | Árharcos | Online összehasonlít |
| Döntésképtelen Döme | Döntéshalasztó | Feleség dönt |
| KKV Károly | Kisvállalkozó | 15 vonal, SLA |
| Ingatlanos Ildi | Utazó szakember | Roaming, hotspot |
| Influenszer Timi | Content creator | Adat, 4K feltöltés |

## Értékelési kategóriák

1. Cél elérése
2. Kommunikáció tisztasága
3. Aktív figyelem
4. Empátia
5. Kérdezéstechnika
6. Meggyőzőerő
7. Professzionalizmus
8. Konfliktuskezelés
9. Adaptivitás
10. Összteljesítmény

Plusz mérőszámok: nyitott/zárt/feltáró kérdések, összefoglalások, problémafelismerés %, beszédarány %.

## Projekt struktúra

```
JaneBond_v02/
├── scripts/start-janebond-v02.bat
├── backend/
│   ├── simulator.py           # Érvelő ügyfél agent
│   ├── seller_agent.py        # Sales folyamat
│   ├── sales_tracker.py       # Fázis követés
│   └── performance_analyzer.py
├── data/scenarios/            # 10 perszóna YAML
└── frontend/public/           # Pink web UI
```

## Saját perszóna szerkesztése

Másold le egy meglévő fájlt a `data/scenarios/` mappában, szerkeszd Notepad++-ban, majd indítsd újra az appot.
