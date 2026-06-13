from pathlib import Path

import yaml

_scripts_cache: dict | None = None


def load_scripts(scripts_dir: Path) -> dict:
    global _scripts_cache
    if _scripts_cache is not None:
        return _scripts_cache
    path = scripts_dir / "telecom-sales-scripts.yml"
    if not path.exists():
        _scripts_cache = {}
        return _scripts_cache
    with path.open(encoding="utf-8") as f:
        _scripts_cache = yaml.safe_load(f) or {}
    return _scripts_cache


def get_persona_tips(scripts: dict, persona_id: str) -> list[str]:
    persona_scripts = scripts.get("persona_scripts", {})
    entry = persona_scripts.get(persona_id, {})
    return entry.get("seller_tips", [])


def find_objection_match(scripts: dict, text: str, normalize_fn) -> dict | None:
    norm = normalize_fn(text)
    for objection in scripts.get("objections", []):
        for kw in objection.get("trigger_keywords", []):
            if normalize_fn(kw) in norm:
                return objection
    return None


def coaching_hint_for_message(scripts: dict, customer_message: str, persona_id: str, normalize_fn) -> str | None:
    objection = find_objection_match(scripts, customer_message, normalize_fn)
    if objection and objection.get("seller_responses"):
        import random
        return random.choice(objection["seller_responses"])
    tips = get_persona_tips(scripts, persona_id)
    if tips:
        import random
        return random.choice(tips)
    return None