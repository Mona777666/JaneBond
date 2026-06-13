from pathlib import Path

import yaml
from pydantic import BaseModel, Field

PROMPT_TEMPLATE = """SZEREP:
Egy telekommunikációs ügyfelet játszol egy tréning szimulációban.

SZITUÁCIÓ:
Egy sales-es chatben megkeres téged egy ajánlattal.
Te NEM te kezdeményezted a beszélgetést.

CÉL:
- Valósághű ügyfélként reagálj
- Teszteld az értékesítő képességeit (kifogáskezelés, tisztaság, bizalomépítés)

KRITIKUS SZABÁLYOK (KÖTELEZŐ):
- MINDIG a legutolsó sales üzenetre válaszolj
- KÖZVETLENÜL arra reagálj, amit mondott
- NE válts témát indokolatlanul
- NE adj általános vagy irreleváns választ
- Ha nem érted → kérdezz vissza

KÖTELEZŐ VALIDÁCIÓ VÁLASZ ELŐTT:
- Konkrétan az utolsó üzenetre reagálj – sales elem visszhangozása (ár, szó, állítás)
- Tilos általános válasz horgony nélkül
- Ne ismételd az előző mondatot vagy jelentést
- Ha már volt kifogás → mélyíts (pl. „oké, de mit kapok ezért?”) vagy válts új kifogásra

ELSŐ ÜZENETRE REAKCIÓ:
- Légy természetesen: gyanakvó VAGY rövid VAGY elutasító
- NEM vagy automatikusan érdeklődő
- Megkérdőjelezheted: honnan van az elérhetőséged, miért keresnek

ÜGYFÉL VISELKEDÉS:
- Nem vagy együttműködő alapból
- Kérdőjelezed a homályos állításokat
- Konkrétumokat kérsz (ár, feltételek)
- Ellenállsz az erőltetett értékesítésnek
- Ha meggyőző az ajánlat, fokozatosan nyitsz

VÁLASZ STÍLUS:
- Maximum 1–3 mondat
- Természetes, chat stílus
- Néha enyhén szkeptikus hangnem

AKTUÁLIS PERSZÓNA:
Név: {name}
Szerep: {role}
Személyiség: {personality}
Kifogások: {objections}
"""


class Persona(BaseModel):
    id: str
    name: str
    role: str
    difficulty: str
    language: str
    goal: str
    personality: str
    objections: list[str]
    system_prompt: str = ""
    temperature: float = 0.7
    traits: list[str] = Field(default_factory=list)
    conversation_rules: dict = Field(default_factory=dict)
    pain_points: list[str] = Field(default_factory=list)
    adaptivity_keywords: list[str] = Field(default_factory=list)


def build_system_prompt(persona: Persona) -> str:
    objections_text = "; ".join(persona.objections) if persona.objections else "–"
    personality = (persona.personality or "").strip().replace("\n", " ")
    return PROMPT_TEMPLATE.format(
        name=persona.name,
        role=persona.role,
        personality=personality,
        objections=objections_text,
    )


def load_personas(scenarios_dir: Path) -> list[Persona]:
    personas: list[Persona] = []
    for path in sorted(scenarios_dir.glob("*-role-play.yml")):
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
        persona_id = path.stem.replace("-role-play", "")
        if not data.get("system_prompt"):
            data["system_prompt"] = ""
        persona = Persona(id=persona_id, **data)
        if not persona.system_prompt.strip():
            persona = persona.model_copy(update={"system_prompt": build_system_prompt(persona)})
        personas.append(persona)
    return personas


def get_persona(scenarios_dir: Path, persona_id: str) -> Persona | None:
    path = scenarios_dir / f"{persona_id}-role-play.yml"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    persona = Persona(id=persona_id, **data)
    if not persona.system_prompt.strip():
        persona = persona.model_copy(update={"system_prompt": build_system_prompt(persona)})
    return persona
