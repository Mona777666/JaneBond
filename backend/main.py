import base64
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from evaluation_store import build_progress_curve, compare_with_previous, save_evaluation
from gemini_client import GeminiClient
from groq_client import GroqClient, build_groq_messages
from performance_analyzer import analyze_performance
from sales_tracker import track_session
from scenarios import build_system_prompt, get_persona, load_personas
from script_loader import coaching_hint_for_message, load_scripts
from seller_agent import get_agent_info, suggest as seller_suggest
from simulator import (
    _classify_seller_intent,
    _load_customer_base,
    _normalize,
    _trim_to_chat_style,
    reply as simulate_reply,
)

PROJECT_ROOT = Path(os.getenv("JANEBOND_ROOT", Path(__file__).resolve().parent.parent))
SCENARIOS_DIR = Path(os.getenv("SCENARIOS_DIR", PROJECT_ROOT / "data" / "scenarios"))
SCRIPTS_DIR = Path(os.getenv("SCRIPTS_DIR", PROJECT_ROOT / "data" / "scripts"))
STATIC_DIR = Path(os.getenv("STATIC_DIR", PROJECT_ROOT / "frontend" / "public"))

_groq_key = os.getenv("GROQ_API_KEY", "")
CHAT_MODE = os.getenv(
    "CHAT_MODE",
    "groq" if _groq_key.strip() else "simulate",
).lower()

groq_client = GroqClient()
gemini_client = GeminiClient()

app = FastAPI(title="JaneBond v03 Sales Coach API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    persona_id: str
    messages: list[ChatMessage]


class ChatResponse(BaseModel):
    role: str
    content: str
    coaching_hint: str | None = None
    sales_phase: str | None = None
    sales_phase_label: str | None = None
    intent: str | None = None


class SellerSuggestRequest(BaseModel):
    persona_id: str
    messages: list[ChatMessage]


class SellerSuggestResponse(BaseModel):
    content: str
    phase: str
    phase_label: str
    agent_name: str
    agent_company: str
    phases_completed: list[str]
    progress_percent: int


class AnalyzeRequest(BaseModel):
    persona_id: str
    messages: list[ChatMessage]


class VoiceChatRequest(BaseModel):
    persona_id: str
    messages: list[ChatMessage]
    audio_base64: str | None = None
    mime_type: str = "audio/webm"
    transcript: str | None = None


class VoiceChatResponse(BaseModel):
    transcript: str
    role: str
    content: str
    audio_base64: str | None = None
    audio_mime_type: str | None = None
    coaching_hint: str | None = None
    sales_phase: str | None = None
    sales_phase_label: str | None = None
    intent: str | None = None


async def _groq_customer_reply(persona, messages: list[ChatMessage]) -> str:
    system_prompt = persona.system_prompt or build_system_prompt(persona)
    groq_messages = build_groq_messages(system_prompt, messages)
    text = await groq_client.chat(groq_messages, temperature=persona.temperature)
    return _trim_to_chat_style(text, 3)


def _last_seller_intent(messages: list[ChatMessage]) -> str:
    base = _load_customer_base()
    seller_msgs = [m.content for m in messages if m.role == "user"]
    if not seller_msgs:
        return "general"
    turn = len(seller_msgs)
    return _classify_seller_intent(seller_msgs[-1], turn, base)


async def _customer_reply_for_persona(persona, messages: list[ChatMessage], prefer_gemini: bool = False) -> str:
    system_prompt = persona.system_prompt or build_system_prompt(persona)
    if prefer_gemini and gemini_client.configured():
        text = await gemini_client.customer_reply(system_prompt, messages, temperature=persona.temperature)
        return _trim_to_chat_style(text, 3)
    if CHAT_MODE == "groq" and groq_client.configured():
        return await _groq_customer_reply(persona, messages)
    text, _, _, _ = simulate_reply(persona, messages)
    return text


@app.get("/api/health")
async def health():
    gemini_ok = gemini_client.configured()
    if CHAT_MODE == "groq":
        groq_ok = await groq_client.health() if groq_client.configured() else False
        return {
            "status": "ok" if groq_ok else "degraded",
            "mode": "groq",
            "version": "3.0.0",
            "groq": groq_ok,
            "gemini": gemini_ok,
            "model": groq_client.model,
            "voice_model": gemini_client.model if gemini_ok else None,
        }
    return {
        "status": "ok",
        "mode": "simulate",
        "version": "3.0.0",
        "gemini": gemini_ok,
        "model": "beepitett-ervelo-szimulator",
        "voice_model": gemini_client.model if gemini_ok else None,
    }


@app.get("/api/personas")
async def list_personas():
    personas = load_personas(SCENARIOS_DIR)
    return [
        {
            "id": p.id,
            "name": p.name,
            "role": p.role,
            "difficulty": p.difficulty,
            "language": p.language,
            "goal": p.goal,
            "personality": p.personality.strip() if p.personality else "",
            "traits": p.traits,
        }
        for p in personas
    ]


@app.get("/api/seller-agent")
async def seller_agent_info():
    return get_agent_info()


@app.get("/api/sales-tracker")
async def sales_tracker_state(persona_id: str, messages: str = ""):
    """Query param messages: JSON string of messages array (optional helper)."""
    import json

    persona = get_persona(SCENARIOS_DIR, persona_id)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")
    scripts = load_scripts(SCRIPTS_DIR)
    if messages:
        raw = json.loads(messages)
        msgs = [ChatMessage(**m) for m in raw]
    else:
        msgs = []
    return track_session(msgs, scripts)


@app.post("/api/seller-suggest", response_model=SellerSuggestResponse)
async def seller_suggest_endpoint(request: SellerSuggestRequest):
    persona = get_persona(SCENARIOS_DIR, request.persona_id)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")
    info = get_agent_info()
    scripts = load_scripts(SCRIPTS_DIR)
    content, phase, phase_label = seller_suggest(persona, request.messages)
    session = track_session(request.messages, scripts)
    return SellerSuggestResponse(
        content=content,
        phase=phase,
        phase_label=phase_label,
        agent_name=info["name"],
        agent_company=info["company"],
        phases_completed=session["phases_completed"],
        progress_percent=session["progress_percent"],
    )


@app.get("/api/personas/{persona_id}/prompt")
async def get_persona_prompt(persona_id: str):
    persona = get_persona(SCENARIOS_DIR, persona_id)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")
    return {"persona_id": persona_id, "system_prompt": build_system_prompt(persona)}


@app.get("/api/playbook")
async def playbook(persona_id: str | None = None):
    scripts = load_scripts(SCRIPTS_DIR)
    result = {
        "call_flow": scripts.get("call_flow", []),
        "objections": scripts.get("objections", []),
        "sales_flow": scripts.get("sales_flow", []),
    }
    if persona_id:
        result["persona_tips"] = scripts.get("persona_scripts", {}).get(persona_id, {})
    return result


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    persona = get_persona(SCENARIOS_DIR, request.persona_id)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")

    scripts = load_scripts(SCRIPTS_DIR)
    session = track_session(request.messages, scripts)
    intent = _last_seller_intent(request.messages)

    if CHAT_MODE == "groq":
        if not groq_client.configured():
            raise HTTPException(
                status_code=503,
                detail="Groq API nincs beállítva. Állítsd be a GROQ_API_KEY-et (lásd groq.env.example).",
            )
        try:
            text = await _groq_customer_reply(persona, request.messages)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Groq hiba: {exc}") from exc
        hint = coaching_hint_for_message(scripts, text, persona.id, _normalize)
        return ChatResponse(
            role="assistant",
            content=text,
            coaching_hint=hint,
            sales_phase=session["current_phase"],
            sales_phase_label=session["current_phase_label"],
            intent=intent,
        )

    text, hint, phase_hint, intent = simulate_reply(persona, request.messages)
    return ChatResponse(
        role="assistant",
        content=text,
        coaching_hint=hint,
        sales_phase=phase_hint or session["current_phase"],
        sales_phase_label=session["current_phase_label"],
        intent=intent,
    )


@app.post("/api/voice/chat", response_model=VoiceChatResponse)
async def voice_chat(request: VoiceChatRequest):
    persona = get_persona(SCENARIOS_DIR, request.persona_id)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")

    transcript = (request.transcript or "").strip()
    if request.audio_base64:
        if not gemini_client.configured():
            raise HTTPException(
                status_code=503,
                detail="Gemini API nincs beállítva. Állítsd be a GEMINI_API_KEY-et (lásd gemini.env.example).",
            )
        try:
            audio_bytes = base64.b64decode(request.audio_base64)
            transcript = await gemini_client.transcribe_sales_hungarian(audio_bytes, request.mime_type)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Hangfelismerés hiba: {exc}") from exc

    if not transcript:
        raise HTTPException(
            status_code=400,
            detail="Nem sikerült felismerni a beszédet. Próbáld újra, tartsd nyomva a mikrofont.",
        )

    scripts = load_scripts(SCRIPTS_DIR)
    full_messages = list(request.messages) + [ChatMessage(role="user", content=transcript)]
    session = track_session(full_messages, scripts)
    intent = _last_seller_intent(full_messages)

    try:
        # Hang módban ugyanaz a Groq ügyfél-logika mint chatben (megbízhatóbb persona)
        text = await _customer_reply_for_persona(persona, full_messages, prefer_gemini=False)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Ügyfél válasz hiba: {exc}") from exc

    audio_b64 = None
    audio_mime = None
    if gemini_client.configured():
        try:
            audio_b64, audio_mime = await gemini_client.synthesize_customer_hungarian(text)
        except Exception:
            pass

    hint = coaching_hint_for_message(scripts, text, persona.id, _normalize)
    return VoiceChatResponse(
        transcript=transcript,
        role="assistant",
        content=text,
        audio_base64=audio_b64 or None,
        audio_mime_type=audio_mime or None,
        coaching_hint=hint,
        sales_phase=session["current_phase"],
        sales_phase_label=session["current_phase_label"],
        intent=intent,
    )


@app.post("/api/analyze")
async def analyze(request: AnalyzeRequest):
    persona = get_persona(SCENARIOS_DIR, request.persona_id)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")
    if len(request.messages) < 2:
        raise HTTPException(status_code=400, detail="Legalább 2 üzenet szükséges az értékeléshez")

    scripts = load_scripts(SCRIPTS_DIR)
    result = analyze_performance(persona, request.messages, scripts)

    category_comparison = compare_with_previous(result["categories"])
    overall_cat = next((c for c in result["categories"] if c["id"] == "overall_performance"), None)
    overall_score = int(overall_cat["score"]) if overall_cat else 0

    saved = save_evaluation(
        persona_id=persona.id,
        persona_name=persona.name,
        difficulty=persona.difficulty,
        categories=result["categories"],
        metrics=result.get("metrics", {}),
        overall_score=overall_score,
    )

    result["category_comparison"] = category_comparison
    result["progress_curve"] = build_progress_curve()
    result["saved_evaluation"] = {
        "id": saved["id"],
        "timestamp": saved["timestamp"],
        "session_number": result["progress_curve"]["total_sessions"],
    }
    return result


@app.get("/api/evaluations/progress")
async def evaluations_progress():
    return build_progress_curve()


if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
