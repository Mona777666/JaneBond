"""Érvelő ügyfél agent – intent-alapú, validált, utolsó sales üzenetre reagál."""

import random
import re
from pathlib import Path

import yaml

from scenarios import Persona
from script_loader import coaching_hint_for_message, load_scripts
from sales_tracker import track_session

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__import__("os").getenv("SCRIPTS_DIR", PROJECT_ROOT / "data" / "scripts"))

CLOSING_OPENNESS_MIN = 4
CLOSING_TURN_MIN = 7
QUOTE_OPEN = "\u201e"  # „
QUOTE_CLOSE = "\u201d"  # "

POSITIVE_HINTS = [
    "ingyen", "kedvezmeny", "kedvezmény", "rugalmas", "proba", "próba", "demo",
    "garancia", "atvallal", "átvállal", "flotta", "csaladi", "családi", "diak", "diák",
]

EMPATHY_HINTS = ["megertem", "megértem", "ertem a helyzet", "értem a helyzet", "teljesen ertem"]

DISCOVERY_STARTERS = [
    "mi ", "milyen ", "mennyi ", "hány ", "hany ", "mire ", "hol ", "ki ",
    "meddig ", "mikor ", "hogyan ", "melyik ",
]

STOPWORDS = {
    "hogy", "van", "egy", "azt", "meg", "nem", "igen", "mert", "vagy", "milyen",
    "nagy", "jo", "jó", "napot", "szia", "hello", "nekem", "neked", "onnek", "önnek",
    "hogy", "lesz", "volt", "mind", "minden", "most", "csak", "mint", "amit", "amely",
    "the", "and", "for", "you", "your", "from", "with", "this", "that",
}

_customer_base_cache: dict | None = None


def _normalize(text: str) -> str:
    table = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "aeiooouuuaeiooouuu")
    return text.lower().translate(table)


def _load_customer_base() -> dict:
    global _customer_base_cache
    if _customer_base_cache is not None:
        return _customer_base_cache
    path = SCRIPTS_DIR / "customer-agent-base.yml"
    if not path.exists():
        _customer_base_cache = {}
        return _customer_base_cache
    with path.open(encoding="utf-8") as f:
        _customer_base_cache = yaml.safe_load(f) or {}
    return _customer_base_cache


def _trim_to_chat_style(text: str, max_sentences: int = 3) -> str:
    text = " ".join(text.split())
    if not text:
        return text
    parts = re.split(r"(?<=[.!?])\s+", text)
    trimmed = " ".join(parts[:max_sentences]).strip()
    return trimmed if trimmed else text[:200]


def _token_set(text: str) -> set[str]:
    norm = _normalize(text)
    tokens = re.findall(r"[a-z0-9]{3,}", norm)
    return {t for t in tokens if t not in STOPWORDS}


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    sa, sb = _token_set(a), _token_set(b)
    if not sa or not sb:
        return 1.0 if _normalize(a) == _normalize(b) else 0.0
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union else 0.0


def _text_contains_any(text: str, keywords: list[str]) -> bool:
    norm = _normalize(text)
    return any(_normalize(kw) in norm for kw in keywords)


def _has_question(text: str) -> bool:
    return "?" in text


def _is_unclear(text: str, base: dict) -> bool:
    triggers = base.get("intent_triggers", {}).get("unclear", {})
    max_len = triggers.get("max_length", 12)
    stripped = text.strip()
    if len(stripped) < 4:
        return True
    if len(stripped) <= max_len and not _has_question(stripped):
        vague = {"ok", "ja", "hm", "hmm", "igen", "nem", "szia", "hello"}
        if _normalize(stripped) in vague:
            return True
    return False


def _classify_seller_intent(last_msg: str, turn: int, base: dict) -> str:
    if turn == 1:
        return "first_contact"

    norm = _normalize(last_msg)
    triggers = base.get("intent_triggers", {})

    if _is_unclear(last_msg, base):
        return "unclear"

    unlimited_kw = triggers.get("unlimited", {}).get("keywords", [])
    if _text_contains_any(last_msg, unlimited_kw):
        return "unlimited"

    price_cfg = triggers.get("price_only", {})
    price_kw = price_cfg.get("keywords", [])
    also = price_cfg.get("also_requires", [])
    if _text_contains_any(last_msg, price_kw):
        if not also or _text_contains_any(last_msg, also) or any(c.isdigit() for c in last_msg):
            return "price_only"

    vague_kw = triggers.get("vague_offer", {}).get("keywords", [])
    if _text_contains_any(last_msg, vague_kw):
        return "vague_offer"

    closing_kw = triggers.get("closing_resist", {}).get("keywords", [])
    if _text_contains_any(last_msg, closing_kw):
        return "closing_resist"

    empathy_kw = triggers.get("empathy", {}).get("keywords", [])
    if _text_contains_any(last_msg, empathy_kw):
        return "empathy"

    discovery_cfg = triggers.get("discovery_ok", {})
    discovery_kw = discovery_cfg.get("keywords", [])
    if discovery_cfg.get("requires_question") and _has_question(last_msg):
        if _text_contains_any(last_msg, discovery_kw):
            return "discovery_ok"
        if any(norm.startswith(s) for s in DISCOVERY_STARTERS):
            return "discovery_ok"

    next_kw = triggers.get("next_step_ok", {}).get("keywords", []) if "next_step_ok" in triggers else []
    if _text_contains_any(last_msg, next_kw):
        return "next_step_ok"

    return "general"


def _all_trigger_keywords(base: dict) -> list[str]:
    keywords: list[str] = []
    for cfg in base.get("intent_triggers", {}).values():
        keywords.extend(cfg.get("keywords", []))
    return keywords


def _extract_price(last_msg: str) -> str:
    m = re.search(r"(\d[\d\s]*)\s*(?:ft|forint)?", last_msg, re.IGNORECASE)
    if m:
        return m.group(1).strip() + " Ft"
    return ""


def _extract_sales_anchors(last_msg: str, base: dict) -> list[str]:
    anchors: list[str] = []
    norm = _normalize(last_msg)

    price = _extract_price(last_msg)
    if price:
        anchors.append(_normalize(price))
        anchors.append(re.sub(r"\s+", "", _normalize(price)))

    for m in re.finditer(r"[„\"']([^„\"']{2,})[„\"']", last_msg):
        anchors.append(_normalize(m.group(1)))

    for kw in _all_trigger_keywords(base):
        nkw = _normalize(kw)
        if len(nkw) >= 3 and nkw in norm:
            anchors.append(nkw)

    for m in re.finditer(r"\d[\d\s]*", last_msg):
        num = m.group().replace(" ", "")
        if num:
            anchors.append(num)

    for token in re.findall(r"[a-záéíóöőúüűÁÉÍÓÖŐÚÜŰ]{4,}", last_msg, re.IGNORECASE):
        nt = _normalize(token)
        if nt not in STOPWORDS:
            anchors.append(nt)

    seen: set[str] = set()
    unique: list[str] = []
    for a in anchors:
        if a and a not in seen:
            seen.add(a)
            unique.append(a)
    return unique[:8]


def _content_has_anchor(content: str, anchors: list[str]) -> bool:
    if not anchors:
        return True
    norm = _normalize(content)
    return any(a in norm for a in anchors if len(a) >= 2)


def _fill_placeholders(template: str, last_msg: str, anchors: list[str]) -> str:
    price = _extract_price(last_msg) or (anchors[0] if anchors else "ez")
    keyword = ""
    for a in anchors:
        if not a.isdigit() and "ft" not in a and len(a) >= 3:
            keyword = a
            break
    if not keyword and anchors:
        keyword = anchors[0]
    return (
        template.replace("{price}", price)
        .replace("{keyword}", keyword or "ez")
    )


def _inject_anchors(template: str, anchors: list[str], last_msg: str) -> str:
    if _content_has_anchor(template, anchors):
        return template
    if not anchors:
        return template

    display_anchor = _extract_price(last_msg)
    if not display_anchor:
        for a in anchors:
            if not a.isdigit() and len(a) >= 3:
                display_anchor = a
                break
    if not display_anchor:
        display_anchor = anchors[0]

    if display_anchor.isdigit() or "ft" in _normalize(display_anchor):
        prefix = f"{QUOTE_OPEN}{display_anchor}{QUOTE_CLOSE}?"
    else:
        prefix = f"{QUOTE_OPEN}{display_anchor.capitalize()}{QUOTE_CLOSE}?"

    if template and not template.startswith(prefix):
        return f"{prefix} {template}"
    return template


def _validate_response(
    content: str,
    last_msg: str,
    last_customer: str,
    recent_customer: list[str],
    base: dict,
    anchors: list[str],
    intent: str,
) -> tuple[bool, str]:
    rules = base.get("validation_rules", {})
    threshold = rules.get("similarity_threshold", 0.65)

    if last_customer and _similarity(content, last_customer) >= threshold:
        return False, "repeat"

    for prev in recent_customer[-3:]:
        if prev != last_customer and _similarity(content, prev) >= threshold:
            return False, "repeat_recent"

    blocklist = [_normalize(x) for x in base.get("generic_blocklist", [])]
    norm_content = _normalize(content)
    if rules.get("block_generic_without_anchor", True):
        for blocked in blocklist:
            if blocked and blocked in norm_content and not _content_has_anchor(content, anchors):
                return False, "generic"

    if intent in ("first_contact", "unclear"):
        return True, ""

    if rules.get("require_anchor", True) and len(last_msg.strip()) > 12 and anchors:
        if not _content_has_anchor(content, anchors):
            return False, "no_anchor"

    return True, ""


def _session_context(messages: list, base: dict) -> dict:
    seller_msgs = [m.content for m in messages if m.role == "user"]
    customer_msgs = [m.content for m in messages if m.role == "assistant"]

    openness = 0
    weights = base.get("openness_weights", {})
    raised_topics: list[str] = []
    raised_intents: list[str] = []
    intent_counts: dict[str, int] = {}

    for i, msg in enumerate(seller_msgs[:-1], start=1):
        past_intent = _classify_seller_intent(msg, i, base)
        raised_intents.append(past_intent)
        intent_counts[past_intent] = intent_counts.get(past_intent, 0) + 1

    for msg in seller_msgs:
        norm = _normalize(msg)
        if any(h in norm for h in [_normalize(x) for x in EMPATHY_HINTS]):
            openness += weights.get("empathy", 1)
        if _has_question(msg) and any(norm.startswith(s) for s in DISCOVERY_STARTERS):
            openness += weights.get("discovery_ok", 2)
        if any(c.isdigit() for c in msg) and ("ft" in norm or "forint" in norm):
            openness += weights.get("concrete_price", 1)
        if _text_contains_any(msg, ["email", "visszahiv", "visszahív", "kovetkezo", "következő"]):
            openness += weights.get("next_step_ok", 2)

    for cmsg in customer_msgs:
        raised_topics.append(_normalize(cmsg))

    return {
        "openness_level": min(openness, 5),
        "raised_topics": raised_topics,
        "seller_turns": len(seller_msgs),
        "raised_intents": raised_intents,
        "intent_counts": intent_counts,
        "last_customer_reply": customer_msgs[-1] if customer_msgs else "",
        "recent_customer_replies": customer_msgs[-3:],
    }


def _is_too_similar_to_recent(option: str, recent: list[str], threshold: float = 0.6) -> bool:
    return any(_similarity(option, prev) >= threshold for prev in recent)


def _pick_unique(
    options: list[str],
    raised_topics: list[str],
    recent_customer: list[str] | None = None,
) -> str:
    if not options:
        return ""
    recent = recent_customer or []
    available = [
        o for o in options
        if _normalize(o)[:40] not in " ".join(raised_topics)
        and not _is_too_similar_to_recent(o, recent)
    ]
    pool = available if available else [
        o for o in options if not _is_too_similar_to_recent(o, recent)
    ]
    pool = pool if pool else options
    return random.choice(pool)


def _get_response_for_intent(
    persona: Persona,
    intent: str,
    base: dict,
    ctx: dict,
    last_msg: str,
    scripts: dict,
) -> str:
    rules = persona.conversation_rules
    patterns = rules.get("response_patterns", {})
    defaults = base.get("default_responses", {})
    recent = ctx.get("recent_customer_replies", [])

    if intent in patterns:
        val = patterns[intent]
        if isinstance(val, list):
            return _pick_unique(val, ctx["raised_topics"], recent)
        return val

    if intent in defaults:
        opts = defaults[intent]
        if isinstance(opts, list):
            return _pick_unique(opts, ctx["raised_topics"], recent)
        return opts

    first_contact = rules.get("first_contact_replies") or rules.get("greetings", [])
    if intent == "first_contact" and first_contact:
        return _pick_unique(first_contact, ctx["raised_topics"], recent)

    script_line = _pick_script_objection(scripts, last_msg)
    if script_line and intent in ("general", "vague_offer", "price_only"):
        return script_line

    neutral = rules.get("neutral_replies", defaults.get("fallback", ["Mit ért pontosan ez alatt?"]))
    if isinstance(neutral, list):
        return _pick_unique(neutral, ctx["raised_topics"], recent)
    return neutral


def _switch_objection(persona: Persona, ctx: dict) -> str:
    rules = persona.conversation_rules
    recent = ctx.get("recent_customer_replies", [])
    candidates: list[str] = []

    for item in persona.pain_points + persona.objections:
        norm_item = _normalize(item)
        if norm_item not in " ".join(ctx["raised_topics"]):
            candidates.append(item)

    needs = rules.get("needs_lines", [])
    for line in needs:
        if _normalize(line) not in " ".join(ctx["raised_topics"]):
            candidates.append(line)

    frustration = rules.get("frustration_lines", [])
    for line in frustration:
        if _normalize(line) not in " ".join(ctx["raised_topics"]):
            candidates.append(line)

    if candidates:
        return _pick_unique(candidates, ctx["raised_topics"], recent)
    return ""


def _compose_reply(
    persona: Persona,
    intent: str,
    ctx: dict,
    last_msg: str,
    base: dict,
    scripts: dict,
    anchors: list[str],
    attempt: int,
) -> str:
    rules = persona.conversation_rules
    deepen_persona = rules.get("deepen_patterns", {})
    deepen_base = base.get("deepen_responses", {})
    recent = ctx.get("recent_customer_replies", [])
    intent_seen = ctx.get("intent_counts", {}).get(intent, 0) >= 1

    if attempt == 0:
        return _get_response_for_intent(persona, intent, base, ctx, last_msg, scripts)

    if attempt == 1 and (intent_seen or attempt >= 1):
        if intent in deepen_persona:
            tpl = deepen_persona[intent]
            if isinstance(tpl, list):
                tpl = _pick_unique(tpl, ctx["raised_topics"], recent)
            return _fill_placeholders(tpl, last_msg, anchors)
        opts = deepen_base.get(intent, deepen_base.get("general", []))
        if isinstance(opts, list) and opts:
            return _fill_placeholders(
                _pick_unique(opts, ctx["raised_topics"], recent), last_msg, anchors
            )
        if isinstance(opts, str):
            return _fill_placeholders(opts, last_msg, anchors)

    if attempt == 2 and base.get("switch_objection_fallback", True):
        switched = _switch_objection(persona, ctx)
        if switched:
            return switched

    if attempt >= 3:
        kw = anchors[0] if anchors else "ez"
        for a in anchors:
            if not a.isdigit() and len(a) >= 3:
                kw = a
                break
        return f"{QUOTE_OPEN}{kw.capitalize()}{QUOTE_CLOSE}? Mit ért ez alatt pontosan?"

    return _get_response_for_intent(persona, intent, base, ctx, last_msg, scripts)


def _generate_validated_reply(
    persona: Persona,
    intent: str,
    ctx: dict,
    last_msg: str,
    base: dict,
    scripts: dict,
) -> str:
    anchors = _extract_sales_anchors(last_msg, base)
    rules = base.get("validation_rules", {})
    max_attempts = rules.get("max_regenerate_attempts", 4)
    last_customer = ctx.get("last_customer_reply", "")
    recent = ctx.get("recent_customer_replies", [])

    content = ""
    for attempt in range(max_attempts):
        draft = _compose_reply(persona, intent, ctx, last_msg, base, scripts, anchors, attempt)
        draft = _fill_placeholders(draft, last_msg, anchors)
        draft = _inject_anchors(draft, anchors, last_msg)
        ok, _reason = _validate_response(
            draft, last_msg, last_customer, recent, base, anchors, intent
        )
        content = draft
        if ok:
            break
    return content


def _pick_script_objection(scripts: dict, seller_msg: str) -> str | None:
    for objection in scripts.get("objections", []):
        for kw in objection.get("trigger_keywords", []):
            if _normalize(kw) in _normalize(seller_msg):
                lines = objection.get("customer_lines", [])
                if lines:
                    return random.choice(lines)
    return None


def _can_close(ctx: dict, base: dict, last_msg: str) -> bool:
    threshold = base.get("closing_threshold", {})
    min_open = threshold.get("openness_min", CLOSING_OPENNESS_MIN)
    min_turn = threshold.get("turn_min", CLOSING_TURN_MIN)
    if ctx["openness_level"] < min_open or ctx["seller_turns"] < min_turn:
        return False
    return _text_contains_any(last_msg, ["email", "visszahiv", "visszahív", "holnap", "kovetkezo", "következő"])


def _hint_for(scripts: dict, content: str, persona_id: str) -> str | None:
    hint = coaching_hint_for_message(scripts, content, persona_id, _normalize)
    if hint:
        return hint
    entry = scripts.get("persona_scripts", {}).get(persona_id, {})
    tips = entry.get("seller_tips", [])
    return random.choice(tips) if tips else None


def _phase_hint(messages: list, scripts: dict) -> str:
    session = track_session(messages, scripts)
    return session["current_phase"]


def reply(persona: Persona, messages: list) -> tuple[str, str | None, str, str]:
    """Return (content, coaching_hint, sales_phase, intent)."""
    scripts = load_scripts(SCRIPTS_DIR)
    base = _load_customer_base()
    user_messages = [m.content for m in messages if m.role == "user"]
    turn = len(user_messages)
    last_msg = user_messages[-1] if user_messages else ""
    ctx = _session_context(messages, base)
    intent = _classify_seller_intent(last_msg, turn, base)
    phase = _phase_hint(messages, scripts)

    rules = persona.conversation_rules
    closings = rules.get("closings", [])
    if not closings:
        closings = [
            rules.get("closing", "Rendben, küldje emailben – megnézem."),
            "Oké, küldje az ajánlatot írásban.",
        ]
    closings = [c for c in closings if c]

    if _can_close(ctx, base, last_msg):
        content = _pick_unique(closings, ctx["raised_topics"], ctx.get("recent_customer_replies"))
        hint = _hint_for(scripts, content, persona.id)
        return _trim_to_chat_style(content), hint, "lezaras", "closing_accept"

    if intent == "closing_resist" and ctx["openness_level"] < CLOSING_OPENNESS_MIN:
        content = _generate_validated_reply(persona, "closing_resist", ctx, last_msg, base, scripts)
        hint = _hint_for(scripts, content, persona.id)
        return _trim_to_chat_style(content), hint, "kifogas", intent

    content = _generate_validated_reply(persona, intent, ctx, last_msg, base, scripts)

    if intent == "discovery_ok" and ctx["openness_level"] >= 2:
        positive = rules.get("positive_replies", [])
        if positive:
            candidate = _pick_unique(positive, ctx["raised_topics"], ctx.get("recent_customer_replies"))
            anchors = _extract_sales_anchors(last_msg, base)
            candidate = _inject_anchors(candidate, anchors, last_msg)
            ok, _ = _validate_response(
                candidate, last_msg, ctx.get("last_customer_reply", ""),
                ctx.get("recent_customer_replies", []), base, anchors, intent,
            )
            if ok:
                content = candidate

    if intent == "empathy" and rules.get("empathy_replies"):
        candidate = _pick_unique(
            rules["empathy_replies"], ctx["raised_topics"], ctx.get("recent_customer_replies")
        )
        anchors = _extract_sales_anchors(last_msg, base)
        candidate = _inject_anchors(candidate, anchors, last_msg)
        ok, _ = _validate_response(
            candidate, last_msg, ctx.get("last_customer_reply", ""),
            ctx.get("recent_customer_replies", []), base, anchors, intent,
        )
        if ok:
            content = candidate

    hint = _hint_for(scripts, content, persona.id)
    phase_map = {
        "first_contact": "kapcsolatfelvetel",
        "discovery_ok": "igenyfelmeres",
        "closing_resist": "kifogas",
        "price_only": "kifogas",
        "vague_offer": "kifogas",
        "unlimited": "kifogas",
        "empathy": "erdeklodes",
        "next_step_ok": "kovetkezo_lepes",
    }
    phase = phase_map.get(intent, phase)

    return _trim_to_chat_style(content), hint, phase, intent


def get_persona_tips_safe(scripts: dict, persona_id: str) -> list[str]:
    entry = scripts.get("persona_scripts", {}).get(persona_id, {})
    return entry.get("seller_tips", [])
