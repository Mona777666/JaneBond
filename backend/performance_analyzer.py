"""Szabályalapú teljesítményelemzés – Ollama nélkül."""

import re
from dataclasses import dataclass

from scenarios import Persona
from script_loader import find_objection_match, load_scripts
from sales_tracker import CLOSING_KEYWORDS, track_session
from seller_agent import _normalize

CATEGORY_NAMES = {
    "goal_achievement": "Cél elérése",
    "communication_clarity": "Kommunikáció tisztasága",
    "active_listening": "Aktív figyelem",
    "empathy": "Empátia",
    "questioning_technique": "Kérdezéstechnika",
    "persuasiveness": "Meggyőzőerő",
    "professionalism": "Professzionalizmus",
    "conflict_management": "Konfliktuskezelés",
    "adaptability": "Adaptivitás",
    "overall_performance": "Összteljesítmény",
}

OPEN_Q_STARTERS = [
    "ki ", "mi ", "milyen ", "mennyi ", "mikor ", "hol ", "miert ", "miért ",
    "hogyan ", "hogy ", "melyik ", "miben ", "mivel ", "milyen ",
]
CLOSED_Q_PATTERNS = [
    r"\bigen\b.*\?",
    r"\bnem\b.*\?",
    r"\bvagy\b.*\?",
    r"a vagy b\b",
    r"jo igy\b.*\?",
    r"jó így\b.*\?",
]
PROBING_PATTERNS = ["peldaul", "például", "konkretan", "konkrétan", "melyik resz", "melyik rész", "mennyire", "pontosan", "milyen modon", "milyen módon"]
SUMMARY_PATTERNS = ["tehat", "tehát", "osszefoglalva", "összefoglalva", "ha jol ertem", "ha jól értem", "szoval on", "szóval ön", "ertem, hogy", "értem, hogy"]
EMPATHY_PATTERNS = ["megertem", "megértem", "ertem a helyzet", "értem a helyzet", "teljesen ertem", "teljesen értem", "termeszetes", "természetes", "koszonom a turelmet", "köszönöm a tűrelmét"]
FILLER_PATTERNS = ["umm", "öö", "hmm", "na ", "szoval ", "szóval ", "igy ", "így "]
VALUE_PATTERNS = ["kedvezmeny", "kedvezmény", "elony", "előny", "megold", "optimaliz", "csomag", "ajanlat", "ajánlat"]
PROFESSIONAL_PATTERNS = ["jo napot", "jó napot", "kovacs", "kovács", "telkonet", "koszonom", "köszönöm", "zavarhatom", "tisztelettel"]


@dataclass
class CategoryResult:
    id: str
    name: str
    score: int
    justification: str
    improvement: str


def _word_count(text: str) -> int:
    return len(re.findall(r"\w+", text, re.UNICODE))


def _seller_messages(messages: list) -> list[str]:
    return [m.content for m in messages if m.role == "user"]


def _customer_messages(messages: list) -> list[str]:
    return [m.content for m in messages if m.role == "assistant"]


def _count_open_questions(texts: list[str]) -> int:
    count = 0
    for text in texts:
        norm = _normalize(text)
        if "?" not in text:
            continue
        if any(norm.startswith(s) for s in OPEN_Q_STARTERS):
            count += 1
        elif re.search(r"(ki|mi|milyen|mennyi|mikor|hol|miert|hogyan|melyik)\b.*\?", norm):
            count += 1
    return count


def _count_closed_questions(texts: list[str]) -> int:
    count = 0
    for text in texts:
        norm = _normalize(text)
        if "?" not in text:
            continue
        if any(re.search(p, norm) for p in CLOSED_Q_PATTERNS):
            count += 1
    return count


def _count_pattern(texts: list[str], patterns: list[str]) -> int:
    total = 0
    for text in texts:
        norm = _normalize(text)
        total += sum(1 for p in patterns if p in norm)
    return total


def _positive_score(texts: list[str]) -> int:
    hints = ["ingyen", "kedvezmeny", "kedvezmény", "rugalmas", "proba", "próba", "demo", "garancia", "atvallal", "átvállal", "flotta", "csaladi", "családi", "diak", "diák"]
    return sum(1 for t in texts for h in hints if h in _normalize(t))


def _has_closing(texts: list[str]) -> bool:
    return any(_normalize(kw) in _normalize(" ".join(texts)) for kw in CLOSING_KEYWORDS)


def _pain_recognition_pct(seller_texts: list[str], persona: Persona) -> float:
    if not persona.pain_points:
        return 0.0
    combined = _normalize(" ".join(seller_texts))
    matched = sum(1 for pp in persona.pain_points if _normalize(pp) in combined or any(w in combined for w in _normalize(pp).split() if len(w) > 4))
    return round(matched / len(persona.pain_points) * 100, 1)


def _talk_ratio(seller_texts: list[str], customer_texts: list[str]) -> float:
    sw = sum(_word_count(t) for t in seller_texts)
    cw = sum(_word_count(t) for t in customer_texts)
    total = sw + cw
    if total == 0:
        return 0.0
    return round(sw / total * 100, 1)


def _clamp(score: float) -> int:
    return max(0, min(100, int(round(score))))


def _category_result(cat_id: str, score: int, justification: str, improvement: str) -> dict:
    return {
        "id": cat_id,
        "name": CATEGORY_NAMES[cat_id],
        "score": _clamp(score),
        "justification": justification,
        "improvement": improvement,
    }


def analyze_performance(persona: Persona, messages: list, scripts: dict) -> dict:
    seller = _seller_messages(messages)
    customer = _customer_messages(messages)
    session = track_session(messages, scripts)

    open_q = _count_open_questions(seller)
    closed_q = _count_closed_questions(seller)
    probing_q = _count_pattern(seller, PROBING_PATTERNS)
    summaries = _count_pattern(seller, SUMMARY_PATTERNS)
    pain_pct = _pain_recognition_pct(seller, persona)
    talk_ratio = _talk_ratio(seller, customer)
    pos_score = _positive_score(seller)
    has_close = _has_closing(seller)
    empathy_count = _count_pattern(seller, EMPATHY_PATTERNS)
    filler_count = _count_pattern(seller, FILLER_PATTERNS)
    value_count = _count_pattern(seller, VALUE_PATTERNS)
    prof_count = _count_pattern(seller, PROFESSIONAL_PATTERNS)

    avg_len = sum(len(t) for t in seller) / max(len(seller), 1)
    objection_handled = 0
    for i, cmsg in enumerate(customer):
        if find_objection_match(scripts, cmsg, _normalize):
            resp = seller[i + 1] if i + 1 < len(seller) else (seller[i] if i < len(seller) else "")
            if resp and (
                _count_pattern([resp], EMPATHY_PATTERNS) > 0
                or "?" in resp
                or _count_pattern([resp], PROBING_PATTERNS) > 0
            ):
                objection_handled += 1

    adapt_kw = persona.adaptivity_keywords or []
    adapt_hits = sum(1 for t in seller if any(_normalize(k) in _normalize(t) for k in adapt_kw))

    # 1. Cél elérése
    goal_score = 20
    if has_close:
        goal_score += 35
    if "kovetkezo_lepes" in session["phases_completed"] or "lezaras" in session["phases_completed"]:
        goal_score += 25
    goal_score += min(pos_score * 5, 20)
    goal_score += min(session["progress_percent"] * 0.2, 20)

    # 2. Kommunikáció tisztasága
    clarity_score = 70
    if avg_len > 400:
        clarity_score -= 20
    elif avg_len < 30:
        clarity_score -= 15
    clarity_score -= min(filler_count * 8, 30)
    if prof_count > 0:
        clarity_score += 10

    # 3. Aktív figyelem
    listen_score = 30 + summaries * 15 + probing_q * 8 + min(open_q * 5, 25)

    # 4. Empátia
    empathy_score = 25 + empathy_count * 18
    if persona.id == "panaszos-peter" and empathy_count >= 2:
        empathy_score += 20

    # 5. Kérdezéstechnika
    q_total = open_q + closed_q + probing_q
    q_score = 20
    if open_q >= 2:
        q_score += 30
    if probing_q >= 1:
        q_score += 20
    if open_q > 0 and closed_q > 0:
        ratio = open_q / (open_q + closed_q)
        q_score += int(ratio * 30)
    if q_total == 0:
        q_score = 15

    # 6. Meggyőzőerő
    persuasion_score = 20 + value_count * 12 + min(pos_score * 6, 24)
    if any(c.isdigit() for m in seller for c in m):
        persuasion_score += 15
    if "erdeklodes" in session["phases_completed"]:
        persuasion_score += 15

    # 7. Professzionalizmus
    prof_score = 30 + prof_count * 12
    if seller and (
        _normalize(seller[0]).startswith("jo napot") or "kovacs" in _normalize(seller[0])
    ):
        prof_score += 20
    if len(seller) >= 3:
        prof_score += 10

    # 8. Konfliktuskezelés
    obj_total = sum(1 for c in customer if find_objection_match(scripts, c, _normalize))
    conflict_score = 40 if obj_total == 0 else 25 + min(objection_handled * 20, 60)
    if empathy_count > 0 and obj_total > 0:
        conflict_score += 15

    # 9. Adaptivitás
    adapt_score = 30
    if adapt_kw:
        adapt_score += min(adapt_hits * 25, 50)
    if pain_pct >= 50:
        adapt_score += 20
    elif pain_pct >= 25:
        adapt_score += 10

    categories = [
        _category_result(
            "goal_achievement",
            goal_score,
            "A hívás {}zárult, a sales folyamat {}% készült el.".format(
                "sikeresen " if has_close else "nem ért el konkrét záráshoz, ",
                session["progress_percent"],
            ),
            "A következő hívás végén fogalmazz meg konkrét következő lépést (időpont, email, döntés)." if not has_close else "Rögzítsd írásban a megbeszélt következő lépést az ügyféllel.",
        ),
        _category_result(
            "communication_clarity",
            clarity_score,
            "Átlagos üzenethossz: {} karakter{}.".format(
                int(avg_len),
                "; túl sok töltelékszó" if filler_count > 2 else ", érthető struktúra",
            ),
            "Tartsd 2-4 mondatos, lényegre törő válaszokat – egy gondolat, egy kérdés." if avg_len > 250 else "Kerüld a töltelékszavakat (öö, szóval) a még profibb hatásért.",
        ),
        _category_result(
            "active_listening",
            listen_score,
            "{} összefoglalás és {} feltáró kérdés hangzott el.".format(summaries, probing_q),
            "Tegyél fel legalább egy „Ha jól értem, Ön…” összefoglaló mondatot minden 3. üzenet után." if summaries < 1 else "Folytasd az ügyfél szavainak visszhangozását konkrét részletekkel.",
        ),
        _category_result(
            "empathy",
            empathy_score,
            "{} empátia-jelző fordulat az eladó üzeneteiben.".format(empathy_count),
            "Kezdd a kifogások kezelését „Megértem a helyzetét” mondattal, mielőtt ajánlatot teszel.",
        ),
        _category_result(
            "questioning_technique",
            q_score,
            "Nyitott: {}, zárt: {}, feltáró: {} kérdés.".format(open_q, closed_q, probing_q),
            "Minden zárt kérdés előtt tegyél fel egy nyitott feltáró kérdést (Mi/Hogyan/Milyen)." if open_q < closed_q else "Használj több feltáró kérdést: „Például melyik csomag nem megfelelő?”",
        ),
        _category_result(
            "persuasiveness",
            persuasion_score,
            "{} értékajánlat-jelző és konkrét számok {}.".format(
                value_count,
                "szerepeltek" if any(c.isdigit() for m in seller for c in m) else "hiányoztak",
            ),
            "Mutass be egy konkrét számot (Ft/hó, GB, ping ms) az ajánlatnál." if not any(c.isdigit() for m in seller for c in m) else "Kösd össze az előnyt az ügyfél elmondott fájdalompontjával.",
        ),
        _category_result(
            "professionalism",
            prof_score,
            "Bemutatkozás és udvariasság {}.".format(
                "megfelelő volt" if prof_count >= 2 else "javítandó",
            ),
            "Minden hívás elején: név, cég, és „Jól zavarom?” – ez növeli a bizalmat.",
        ),
        _category_result(
            "conflict_management",
            conflict_score,
            "{} ügyfélkifogás, {} kezelve empátiával vagy kérdéssel.".format(obj_total, objection_handled),
            "Kifogásnál ne vitatkozz – kérdezz vissza: melyik rész a gond, az ár vagy a csomag?" if obj_total > objection_handled else "Jó kifogáskezelés – próbáld a következő lépés felé terelni.",
        ),
        _category_result(
            "adaptability",
            adapt_score,
            "Perszóna-specifikus kulcsszavak: {}/{}, fájdalompontok felismerve: {}%.".format(
                adapt_hits, len(adapt_kw) or "?", pain_pct,
            ),
            "Hangoztasd el az ügyfél specifikus igényét (pl. {}) a válaszaidban.".format(
                adapt_kw[0] if adapt_kw else "ping/adat/roaming",
            ),
        ),
    ]

    weighted = (
        categories[0]["score"] * 0.20
        + categories[4]["score"] * 0.15
        + categories[7]["score"] * 0.15
        + sum(c["score"] for c in categories[1:4]) * 0.10 / 3
        + sum(c["score"] for c in categories[5:7]) * 0.10 / 2
        + categories[8]["score"] * 0.10
    )
    overall_just = "Súlyozott átlag a 9 kategória alapján, {} eladó és {} ügyfél üzenettel.".format(
        len(seller), len(customer),
    )
    weakest = min(categories, key=lambda c: c["score"])
    categories.append(
        _category_result(
            "overall_performance",
            weighted,
            overall_just,
            "A következő gyakorlatnál fókuszálj a „{}” fejlesztésére.".format(weakest["name"]),
        )
    )

    strengths = [c for c in categories if c["score"] >= 70][:3]
    if not strengths:
        strengths = sorted(categories, key=lambda c: c["score"], reverse=True)[:2]

    improvements = [c for c in categories if c["score"] <= 50 and c["id"] != "overall_performance"]
    if not improvements:
        improvements = sorted(
            [c for c in categories if c["id"] != "overall_performance"],
            key=lambda c: c["score"],
        )[:3]

    next_goal = (
        "A következő gyakorlat célja: {} – {}".format(
            weakest["name"],
            weakest["improvement"],
        )
    )

    return {
        "categories": categories,
        "metrics": {
            "open_questions": open_q,
            "closed_questions": closed_q,
            "probing_questions": probing_q,
            "summaries": summaries,
            "pain_point_recognition_pct": pain_pct,
            "talk_ratio_pct": talk_ratio,
        },
        "sales_process": session,
        "summary": {
            "strengths": [f"{s['name']} ({s['score']}/100): {s['justification']}" for s in strengths],
            "areas_for_improvement": [f"{i['name']} ({i['score']}/100): {i['improvement']}" for i in improvements],
            "next_practice_goal": next_goal,
        },
        "report_text": _format_report(categories, strengths, improvements, next_goal),
    }


def _format_report(categories: list, strengths: list, improvements: list, next_goal: str) -> str:
    lines = ["=== TELJESÍTMÉNYÉRTÉKELÉS ===", ""]
    for c in categories:
        lines.append(f"## {c['name']}: {c['score']}/100")
        lines.append(f"  Indoklás: {c['justification']}")
        lines.append(f"  Javaslat: {c['improvement']}")
        lines.append("")
    lines.append("ERŐSSÉGEK:")
    for s in strengths:
        lines.append(f"- {s['name']} ({s['score']}/100)")
    lines.append("")
    lines.append("FEJLESZTENDŐ TERÜLETEK:")
    for i in improvements:
        lines.append(f"- {i['name']} ({i['score']}/100): {i['improvement']}")
    lines.append("")
    lines.append("KÖVETKEZŐ GYAKORLÁSI CÉL:")
    lines.append(f"- {next_goal}")
    return "\n".join(lines)
