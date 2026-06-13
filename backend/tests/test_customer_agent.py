"""Ügyfél-agent viselkedés tesztek – validáció, horgonyzás, ismétlés-megelőzés."""

import os
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

os.environ.setdefault("SCENARIOS_DIR", str(BACKEND.parent / "data" / "scenarios"))
os.environ.setdefault("SCRIPTS_DIR", str(BACKEND.parent / "data" / "scripts"))

from scenarios import get_persona, load_personas
from simulator import (
    _classify_seller_intent,
    _extract_sales_anchors,
    _load_customer_base,
    _similarity,
    _trim_to_chat_style,
    _validate_response,
    reply,
)


class Msg:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content


@pytest.fixture
def base():
    return _load_customer_base()


@pytest.fixture
def persona():
    return get_persona(Path(os.environ["SCENARIOS_DIR"]), "panaszos-peter")


def test_load_ten_personas():
    personas = load_personas(Path(os.environ["SCENARIOS_DIR"]))
    assert len(personas) == 10


def test_first_contact_intent(base):
    intent = _classify_seller_intent("Szia, van egy szuper ajánlatom számodra.", 1, base)
    assert intent == "first_contact"


def test_unlimited_intent(base):
    intent = _classify_seller_intent("Korlátlan adatot kapsz.", 2, base)
    assert intent == "unlimited"


def test_price_only_intent(base):
    intent = _classify_seller_intent("Csak 9990 Ft havonta.", 2, base)
    assert intent == "price_only"


def test_trim_max_three_sentences():
    text = "Egy. Kettő. Három. Négy. Öt."
    assert _trim_to_chat_style(text, 3) == "Egy. Kettő. Három."


def test_extract_price_anchor(base):
    anchors = _extract_sales_anchors("Csak 9990 Ft havonta.", base)
    assert any("9990" in a for a in anchors)


def test_validate_rejects_generic_without_anchor(base):
    anchors = _extract_sales_anchors("Csak 9990 Ft havonta.", base)
    ok, reason = _validate_response(
        "És ez nekem miben segít?",
        "Csak 9990 Ft havonta.",
        "",
        [],
        base,
        anchors,
        "price_only",
    )
    assert not ok
    assert reason in ("generic", "no_anchor")


def test_validate_accepts_anchored_reply(base):
    anchors = _extract_sales_anchors("Csak 9990 Ft havonta.", base)
    ok, reason = _validate_response(
        "9990 Ft? Ez tobb, mint amit most fizetek.",
        "Csak 9990 Ft havonta.",
        "",
        [],
        base,
        anchors,
        "price_only",
    )
    assert ok
    assert reason == ""


def test_validate_rejects_repeat(base):
    prev = "Csak? A szamlam minden honapban mas - miert lenne ez mas?"
    ok, reason = _validate_response(
        prev,
        "Csak 9990 Ft havonta.",
        prev,
        [prev],
        base,
        _extract_sales_anchors("Csak 9990 Ft havonta.", base),
        "price_only",
    )
    assert not ok
    assert reason == "repeat"


def test_first_contact_reply_skeptical(persona):
    msgs = [Msg("user", "Szia, van egy szuper ajánlatom számodra.")]
    content, _, _, intent = reply(persona, msgs)
    assert intent == "first_contact"
    norm = content.lower()
    assert any(k in norm for k in ("szám", "szam", "miért", "mier", "kértem", "kertem", "telekom"))


def test_response_contains_price_anchor(persona):
    msgs = [
        Msg("user", "Jó napot."),
        Msg("assistant", "Miért keresnek?"),
        Msg("user", "Csak 9990 Ft havonta."),
    ]
    content, _, _, intent = reply(persona, msgs)
    assert intent == "price_only"
    norm = content.lower()
    assert "9990" in norm or "csak" in norm or "ft" in norm


def test_unlimited_reply_challenges(persona):
    msgs = [
        Msg("user", "Jó napot, TelkoNet."),
        Msg("assistant", "Honnan van a számom?"),
        Msg("user", "Korlátlan adatot kapsz."),
    ]
    content, _, _, intent = reply(persona, msgs)
    assert intent == "unlimited"
    assert "korlátlan" in content.lower() or "korlatlan" in content.lower() or "limit" in content.lower()


def test_price_only_reply_skeptical(persona):
    msgs = [
        Msg("user", "Jó napot."),
        Msg("assistant", "Miért keresnek?"),
        Msg("user", "Csak 9990 Ft havonta."),
    ]
    content, _, _, intent = reply(persona, msgs)
    assert intent == "price_only"
    assert "csak" in content.lower() or "fizet" in content.lower() or "több" in content.lower() or "9990" in content


def test_no_semantic_repeat(persona):
    msgs = [
        Msg("user", "Szia, van egy szuper ajánlatom."),
        Msg("assistant", "Na, megint telekomos? Honnan van a számom?"),
        Msg("user", "Szia, van egy szuper ajánlatom."),
    ]
    content, _, _, _ = reply(persona, msgs)
    assert _similarity(content, msgs[1].content) < 0.65


def test_price_deepens_on_repeat(persona):
    first_reply = "Csak? A szamlam minden honapban mas - miert lenne ez mas?"
    msgs = [
        Msg("user", "Jó napot."),
        Msg("assistant", "Miért keresnek?"),
        Msg("user", "Csak 9990 Ft havonta."),
        Msg("assistant", first_reply),
        Msg("user", "Csak 9990 Ft havonta, komolyan."),
    ]
    content, _, _, intent = reply(persona, msgs)
    assert intent == "price_only"
    assert _similarity(content, first_reply) < 0.65
    norm = content.lower()
    assert any(k in norm for k in ("mit kapok", "reakcio", "reakció", "support", "9990", "rejtett", "tartalmaz"))


def test_no_generic_without_anchor(persona):
    msgs = [
        Msg("user", "Jó napot."),
        Msg("assistant", "Honnan van a számom?"),
        Msg("user", "Korlátlan adatot kapsz, garantáltan a legjobb."),
    ]
    content, _, _, _ = reply(persona, msgs)
    blocklist = [_normalize(x) for x in _load_customer_base().get("generic_blocklist", [])]
    norm = content.lower().replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ö", "o").replace("ő", "o").replace("ú", "u").replace("ü", "u").replace("ű", "u")
    for blocked in blocklist:
        if blocked in norm:
            assert _extract_sales_anchors(msgs[-1].content, _load_customer_base())
            break
    else:
        assert "korlátlan" in content.lower() or "korlatlan" in content.lower() or "garant" in content.lower() or "limit" in content.lower()


def _normalize(text: str) -> str:
    table = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "aeiooouuuaeiooouuu")
    return text.lower().translate(table)
