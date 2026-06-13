import random
import re
from pathlib import Path

from scenarios import Persona
from script_loader import find_objection_match, load_scripts

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__import__("os").getenv("SCRIPTS_DIR", PROJECT_ROOT / "data" / "scripts"))

PHASE_ORDER = [
    "kapcsolatfelvetel",
    "ertekajanlat",
    "jogosultsag",
    "igenyfelmeres",
    "fajdalompont",
    "erdeklodes",
    "kovetkezo_lepes",
    "lezaras",
]

PHASE_LABELS = {
    "kapcsolatfelvetel": "Kapcsolatfelvétel",
    "ertekajanlat": "Értékajánlat",
    "jogosultsag": "Jogosultság",
    "igenyfelmeres": "Igényfelmérés",
    "fajdalompont": "Fájdalompontok",
    "erdeklodes": "Érdeklődés",
    "kovetkezo_lepes": "Következő lépés",
    "kifogas": "Kifogáskezelés",
    "lezaras": "Lezárás",
}

PERSONA_FOCUS = {
    "gamer-grego": {
        "ertekajanlat": "stabil, alacsony pingű otthoni internetet optimalizálunk játékhoz",
        "igenyfelmeres": "PC-n, konzolon vagy mindkettőn játszik? Milyen pinget tapasztal esténként?",
        "fajdalompont": "A lag és az esti csúcsidőbeli lassulás szokott gond lenni?",
        "erdeklodes": "Van dedikált gamer csomagunk stabil pinggel – érdemes megnézni",
        "kovetkezo_lepes": "Küldök egy összehasonlítást a gamer csomagról emailben",
    },
    "panaszos-peter": {
        "ertekajanlat": "dedikált ügyfélszolgálati vonalat és jobb lefedettséget kínálunk panaszok után",
        "igenyfelmeres": "Mi volt a legnagyobb probléma – support, lefedettség vagy a számla?",
        "fajdalompont": "Mennyi ideig kellett várnia legutóbb? Melyik területen rossz a lefedettség?",
        "erdeklodes": "Van garanciánk a reakcióidőre – érdemes meghallgatni",
        "kovetkezo_lepes": "Összeállítok egy írásos garanciavállalást – küldjem emailben?",
    },
    "analitikus-annamaria": {
        "ertekajanlat": "KKV flottát kínálunk központi számlázással és SLA-val",
        "igenyfelmeres": "Hány vonalra van szükség? Mi a jelenlegi vonalankénti díj?",
        "fajdalompont": "Mi a legnagyobb költségtétel – flotta, roaming vagy adminisztráció?",
        "erdeklodes": "Készítek TCO összehasonlítást 24 hónapra – Excelben küldöm",
        "kovetkezo_lepes": "Küldöm a részletes flotta ajánlatot és SLA-t emailben hétfőig",
    },
    "husegu-helga": {
        "ertekajanlat": "átállítást és szerződés-átvállalást kínálunk, ha üzletileg megéri",
        "igenyfelmeres": "Meddig tart a jelenlegi szerződés? TV-t és netet is használ?",
        "fajdalompont": "Mi a legnagyobb gond – ár, büntetés vagy a váltás macerája?",
        "erdeklodes": "Ha átvállaljuk a szerződést, számítana az ajánlat?",
        "kovetkezo_lepes": "Kiszámolom az átvállalás költségét és küldöm írásban",
    },
    "technofob-tibor": {
        "ertekajanlat": "egyszerű, érthető mobil és vezetékes csomagot kínálunk fix havi díjjal",
        "igenyfelmeres": "Telefonálni szeretne, vagy otthon is kell net? Mennyit fizet most havonta?",
        "fajdalompont": "Mi zavarja – a bonyolult számla vagy hogy nem érti a csomagot?",
        "erdeklodes": "Mutatok egy egyszerű csomagot – csak telefonálás és alap net",
        "kovetkezo_lepes": "Küldöm papíron is az ajánlatot, vagy hívjam vissza a lányával együtt?",
    },
    "versenyzo-viktor": {
        "ertekajanlat": "ma érvényes kedvezményes csomagot kínálunk beállítással és supporttal",
        "igenyfelmeres": "Melyik online ajánlathoz hasonlít? Mennyi a jelenlegi havi díj?",
        "fajdalompont": "Az ár a gond, vagy ami benne van a csomagban?",
        "erdeklodes": "Ha ma megoldjuk beállítással, jobb lenne, mint amit online lát?",
        "kovetkezo_lepes": "Küldöm az összehasonlító táblázatot emailben még ma",
    },
    "donteskeptelen-dome": {
        "ertekajanlat": "egyszerű, átlátható mobil-, internet- és TV csomagokat kínálunk",
        "igenyfelmeres": "Mobilra, otthoni netre vagy TV-re gondol leginkább?",
        "fajdalompont": "Mi okozza a legnagyobb fejfájást – ár, bonyolultság vagy a döntés?",
        "erdeklodes": "Mutatok két egyszerű opciót, A és B – könnyebb így választani",
        "kovetkezo_lepes": "Hívjam vissza holnap este, amikor a család együtt van?",
    },
    "kkv-karoly": {
        "ertekajanlat": "15 vonalas üzleti flottát kínálunk SLA-val és központi adminnal",
        "igenyfelmeres": "Hány vonal kell? Van fix net az irodában is?",
        "fajdalompont": "Mi a kritikus – leállás, ár vagy a flotta kezelése?",
        "erdeklodes": "Van üzleti SLA-nk – reakcióidő garantáltan rögzítve",
        "kovetkezo_lepes": "Küldöm a flotta és SLA ajánlatot emailben hétfő reggelig",
    },
    "ingatlanos-ildi": {
        "ertekajanlat": "nagy adatkeretű mobilnetet roaminggal és hotspot támogatással",
        "igenyfelmeres": "Mennyi GB megy el naponta? Milyen gyakran utazik vidékre?",
        "fajdalompont": "A lefedettség vagy a roaming díj a nagyobb gond?",
        "erdeklodes": "Van olyan csomagunk, ami korlátlan hotspotot ad vidéken is",
        "kovetkezo_lepes": "Küldöm a roaming csomag részleteit – holnap visszahívom",
    },
    "influenszer-timi": {
        "ertekajanlat": "nagy adatkeretű mobilnetet és gyors feltöltést biztosítunk tartalomkészítőknek",
        "igenyfelmeres": "Mennyi GB megy el havonta feltöltésen és streamen?",
        "fajdalompont": "Az adatkeret vagy a feltöltési sebesség a szűk keresztmetszet?",
        "erdeklodes": "Van olyan csomagunk, ami bírja a 4K feltöltést is",
        "kovetkezo_lepes": "Összeállítok egy nagy adatkeretes ajánlatot – mikor nézheti meg?",
    },
}


def _normalize(text: str) -> str:
    table = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "aeiooouuuaeiooouuu")
    return text.lower().translate(table)


def _fill_placeholders(text: str, agent: dict) -> str:
    replacements = {
        "[Név]": agent.get("name", "Kovács Anna"),
        "[nev]": agent.get("name", "Kovács Anna"),
        "[Cég]": agent.get("company", "TelkoNet"),
        "[ceg]": agent.get("company", "TelkoNet"),
        "[ceg]tol": f"{agent.get('company', 'TelkoNet')}-tól",
        "[Cég]-től": f"{agent.get('company', 'TelkoNet')}-től",
        "[Cég]-től.": f"{agent.get('company', 'TelkoNet')}-től.",
    }
    result = text
    for key, val in replacements.items():
        result = result.replace(key, val)
    result = re.sub(r"\[ertekajánlat[^\]]*\]", agent.get("value_prop", "optimalizálni a telekom költségeket"), result)
    result = re.sub(r"\[ertekajanlat[^\]]*\]", agent.get("value_prop", "optimalizálni a telekom költségeket"), result)
    result = re.sub(r"\[indok\]", "ez illeszkedik az igényeihez", result)
    result = re.sub(r"\[fajdalompont\]", "amit említett", result)
    result = re.sub(r"\[celar\]", "4990", result)
    result = re.sub(r"\[következő lépés\]", "a megbeszélt időpontban visszahívom", result)
    return result


def _get_flow_phase(scripts: dict, phase_id: str) -> dict:
    for entry in scripts.get("sales_flow", []):
        if entry.get("phase") == phase_id:
            return entry
    for entry in scripts.get("call_flow", []):
        if entry.get("phase") == phase_id:
            return entry
    return {}


def _pick_line(phase: dict, key: str = "seller_lines") -> str | None:
    lines = phase.get(key) or phase.get("seller_questions") or []
    return random.choice(lines) if lines else None


def _detect_objection_phase(messages: list) -> bool:
    assistant_msgs = [m.content for m in messages if m.role == "assistant"]
    if not assistant_msgs:
        return False
    scripts = load_scripts(SCRIPTS_DIR)
    return find_objection_match(scripts, assistant_msgs[-1], _normalize) is not None


def _current_phase_index(seller_turns: int, in_objection: bool) -> int:
    if in_objection and seller_turns > 0:
        return min(seller_turns, len(PHASE_ORDER) - 1)
    return min(seller_turns, len(PHASE_ORDER) - 1)


def suggest(persona: Persona, messages: list) -> tuple[str, str, str]:
    """Return (seller_message, phase_id, phase_label)."""
    scripts = load_scripts(SCRIPTS_DIR)
    agent = scripts.get("seller_agent", {})
    seller_turns = sum(1 for m in messages if m.role == "user")
    last_customer = next((m.content for m in reversed(messages) if m.role == "assistant"), "")

    objection = find_objection_match(scripts, last_customer, _normalize) if last_customer else None
    if objection and objection.get("seller_responses"):
        line = random.choice(objection["seller_responses"])
        return _fill_placeholders(line, agent), "kifogas", PHASE_LABELS["kifogas"]

    phase_idx = _current_phase_index(seller_turns, False)
    phase_id = PHASE_ORDER[phase_idx]
    phase_data = _get_flow_phase(scripts, phase_id)

    focus = PERSONA_FOCUS.get(persona.id, {}).get(phase_id)
    if focus:
        content = _fill_placeholders(focus, agent)
        if phase_id in ("igenyfelmeres", "fajdalompont"):
            content = content if "?" in content else f"{content}?"
        return content, phase_id, PHASE_LABELS.get(phase_id, phase_id)

    line = _pick_line(phase_data)
    if not line and phase_id == "igenyfelmeres":
        line = _pick_line(phase_data, "seller_questions")
    if not line:
        fallback = scripts.get("seller_agent", {}).get("fallback_lines", {})
        line = fallback.get(phase_id) or "Köszönöm. Mesélne még a jelenlegi szolgáltatásáról?"

    return _fill_placeholders(line, agent), phase_id, PHASE_LABELS.get(phase_id, phase_id)


def get_agent_info() -> dict:
    scripts = load_scripts(SCRIPTS_DIR)
    agent = scripts.get("seller_agent", {})
    return {
        "name": agent.get("name", "Kovács Anna"),
        "company": agent.get("company", "TelkoNet"),
        "title": agent.get("title", "Telekom értékesítő"),
        "phases": [{"id": p, "label": PHASE_LABELS[p]} for p in PHASE_ORDER],
    }
