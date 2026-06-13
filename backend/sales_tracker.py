"""Sales folyamat követés – fázis azonosítás és session állapot."""

from script_loader import find_objection_match, load_scripts
from seller_agent import PHASE_LABELS, PHASE_ORDER, _normalize

CLOSING_KEYWORDS = [
    "visszahiv",
    "visszahív",
    "emailben",
    "megegyezt",
    "kovetkezo lepes",
    "következő lépés",
    "megbeszelt",
    "megbeszélt",
    "szep napot",
    "szép napot",
    "koszonom az idejet",
    "köszönöm az idejét",
    "rendben, kuldom",
    "rendben, küldöm",
]

INTRO_KEYWORDS = ["jo napot", "jó napot", "kovacs", "kovács", "telkonet", "zavarhatom", "bemutatkoz"]
VALUE_KEYWORDS = ["ertek", "érték", "optimaliz", "koltseg", "költség", "kedvezmeny", "kedvezmény"]
AUTH_KEYWORDS = ["dont", "dönt", "foglalkozik", "illetékes", "jogosultsag", "jogosultság"]
DISCOVERY_KEYWORDS = [
    "melyik szolgaltato",
    "melyik szolgáltató",
    "hany vonal",
    "hány vonal",
    "jelenleg",
    "mennyire elegedett",
    "mennyire elégedett",
    "mire hasznal",
    "mire használ",
    "mi a legfontosabb",
]
PAIN_KEYWORDS = ["fajdalom", "fájdalom", "problema", "probléma", "kihivas", "kihívás", "nem eleg", "nem elég", "lassu", "lassú"]
INTEREST_KEYWORDS = ["erdekes", "érdekes", "mutatnam", "mutatnám", "megoldjuk", "lehetoseg", "lehetőség", "ajanlat", "ajánlat"]
NEXT_STEP_KEYWORDS = ["osszehasonlit", "összehasonlít", "konzultacio", "konzultáció", "dijmentes", "díjmentes", "15-20", "kovetkezo", "következő"]


def _msg_matches(text: str, keywords: list[str]) -> bool:
    norm = _normalize(text)
    return any(_normalize(kw) in norm for kw in keywords)


def detect_phase_for_message(content: str, scripts: dict, is_objection_response: bool = False) -> str:
    if is_objection_response:
        return "kifogas"
    if _msg_matches(content, CLOSING_KEYWORDS):
        return "lezaras"
    if _msg_matches(content, NEXT_STEP_KEYWORDS):
        return "kovetkezo_lepes"
    if _msg_matches(content, INTEREST_KEYWORDS):
        return "erdeklodes"
    if _msg_matches(content, PAIN_KEYWORDS):
        return "fajdalompont"
    if _msg_matches(content, DISCOVERY_KEYWORDS) or "?" in content:
        if _msg_matches(content, DISCOVERY_KEYWORDS):
            return "igenyfelmeres"
    if _msg_matches(content, AUTH_KEYWORDS):
        return "jogosultsag"
    if _msg_matches(content, VALUE_KEYWORDS):
        return "ertekajanlat"
    if _msg_matches(content, INTRO_KEYWORDS):
        return "kapcsolatfelvetel"
    return "igenyfelmeres"


def track_session(messages: list, scripts: dict | None = None) -> dict:
    """Üzenetek alapján sales folyamat állapot."""
    from pathlib import Path
    import os

    if scripts is None:
        root = Path(__file__).resolve().parent.parent
        scripts_dir = Path(os.getenv("SCRIPTS_DIR", root / "data" / "scripts"))
        scripts = load_scripts(scripts_dir)

    seller_msgs = [m.content for m in messages if m.role == "user"]
    customer_msgs = [m.content for m in messages if m.role == "assistant"]

    phases_hit: list[str] = []
    phase_history: list[dict] = []

    for i, msg in enumerate(seller_msgs):
        last_customer = customer_msgs[i - 1] if i > 0 and i - 1 < len(customer_msgs) else ""
        is_obj = bool(last_customer and find_objection_match(scripts, last_customer, _normalize))
        phase_id = detect_phase_for_message(msg, scripts, is_objection_response=is_obj)
        if phase_id not in phases_hit:
            phases_hit.append(phase_id)
        phase_history.append(
            {
                "turn": i + 1,
                "phase": phase_id,
                "phase_label": PHASE_LABELS.get(phase_id, phase_id),
            }
        )

    current_phase = phase_history[-1]["phase"] if phase_history else "kapcsolatfelvetel"
    current_label = PHASE_LABELS.get(current_phase, current_phase)

    completed = [p for p in PHASE_ORDER if p in phases_hit]
    progress_pct = int(len(completed) / len(PHASE_ORDER) * 100) if PHASE_ORDER else 0

    return {
        "current_phase": current_phase,
        "current_phase_label": current_label,
        "phases_completed": completed,
        "phase_history": phase_history,
        "progress_percent": progress_pct,
        "seller_turns": len(seller_msgs),
        "customer_turns": len(customer_msgs),
        "all_phases": [{"id": p, "label": PHASE_LABELS.get(p, p)} for p in PHASE_ORDER],
    }
