"""Értékelések mentése, kategória-összehasonlítás és fejlődési görbe."""

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(os.getenv("JANEBOND_ROOT", Path(__file__).resolve().parent.parent))
EVAL_DIR = Path(os.getenv("EVALUATIONS_DIR", PROJECT_ROOT / "data" / "evaluations"))
HISTORY_FILE = EVAL_DIR / "history.json"


def _ensure_dir() -> None:
    EVAL_DIR.mkdir(parents=True, exist_ok=True)


def _load_history() -> list[dict]:
    _ensure_dir()
    if not HISTORY_FILE.is_file():
        return []
    try:
        with HISTORY_FILE.open(encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save_history(records: list[dict]) -> None:
    _ensure_dir()
    with HISTORY_FILE.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def _category_scores(categories: list[dict]) -> dict[str, int]:
    return {c["id"]: int(c.get("score", 0)) for c in categories if c.get("id")}


def save_evaluation(
    persona_id: str,
    persona_name: str,
    difficulty: str,
    categories: list[dict],
    metrics: dict,
    overall_score: int,
) -> dict:
    record = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "persona_id": persona_id,
        "persona_name": persona_name,
        "difficulty": difficulty,
        "overall_score": overall_score,
        "categories": [
            {"id": c["id"], "name": c["name"], "score": int(c["score"])}
            for c in categories
            if c.get("id")
        ],
        "metrics": metrics,
    }
    history = _load_history()
    history.append(record)
    _save_history(history)
    return record


def compare_with_previous(categories: list[dict]) -> dict[str, dict]:
    """Kategóriánként: legutóbbi mentett értékeléshez képest delta."""
    history = _load_history()
    if not history:
        return {}
    previous = history[-1]
    prev_scores = {c["id"]: c["score"] for c in previous.get("categories", [])}
    comparison: dict[str, dict] = {}
    for cat in categories:
        cat_id = cat.get("id")
        if not cat_id or cat_id == "overall_performance":
            continue
        prev = prev_scores.get(cat_id)
        if prev is None:
            continue
        current = int(cat["score"])
        comparison[cat_id] = {
            "previous_score": prev,
            "delta": current - prev,
            "previous_date": previous.get("timestamp"),
        }
    return comparison


def build_progress_curve(limit: int = 20) -> dict:
    """Fejlődési görbe adatok: utolsó N értékelés összpont és kategóriák."""
    history = _load_history()
    slice_ = history[-limit:]
    points = []
    for rec in slice_:
        ts = rec.get("timestamp", "")
        label = ts[:10] if ts else "?"
        scores = {c["id"]: c["score"] for c in rec.get("categories", [])}
        points.append(
            {
                "id": rec.get("id"),
                "date": label,
                "timestamp": ts,
                "persona_name": rec.get("persona_name", ""),
                "overall_score": rec.get("overall_score", scores.get("overall_performance", 0)),
                "scores": scores,
            }
        )
    category_ids = [
        "goal_achievement",
        "communication_clarity",
        "active_listening",
        "empathy",
        "questioning_technique",
        "persuasiveness",
        "professionalism",
        "conflict_management",
        "adaptability",
        "overall_performance",
    ]
    return {
        "points": points,
        "category_ids": category_ids,
        "total_sessions": len(history),
    }
