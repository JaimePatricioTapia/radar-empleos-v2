"""Motor de afinidad CV y aprendizaje de preferencias sin llamadas a Gemini.

La afinidad profesional se calcula con evidencia trazable del CV. El aprendizaje
de decisiones del usuario sólo ajusta la prioridad personal; nunca inventa
competencias ni modifica la afinidad curricular.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from src.cv.skills_profile import SKILL_TAXONOMY

STOPWORDS = {
    "para", "con", "sin", "por", "del", "las", "los", "una", "uno", "que",
    "desde", "sobre", "entre", "como", "jefe", "cargo", "analista", "senior",
    "junior", "profesional", "especialista", "coordinador", "coordinadora",
    "gestion", "control", "servicio", "servicios", "empresa", "mineria",
    "minero", "minera", "proyecto", "proyectos", "sistema", "sistemas",
}
MINING_SKILLS = {"mining_operations", "raise_boring", "mining_processes", "continuity", "codelco"}
ROLE_SKILLS = {
    "business": {"business_analysis", "requirements", "processes", "user_stories", "stakeholders"},
    "project": {"project_management", "digital_transformation", "devops", "jira", "confluence"},
    "product": {"user_stories", "backlog_prioritization", "digital_channels", "stakeholders"},
    "data": {"sql", "power_query", "power_bi", "big_data", "rstudio", "colab"},
    "mining": MINING_SKILLS | {"tech_risk", "cybersecurity", "sql", "power_bi"},
}
ROLE_PATTERNS = {
    "business": ("business analyst", "analista de negocio", "analista funcional", "analista de procesos"),
    "project": ("project manager", "jefe de proyectos", "pm ", "pmo", "gestor de proyectos"),
    "product": ("product owner", "product manager", "po digital"),
    "data": ("analista de datos", "data analyst", "business intelligence", "datos"),
    "mining": ("operaciones mineras", "tecnologia minera", "sistemas mineros", "procesos mineros"),
}


def _norm(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip()


def _tokens(value: Any) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9+#]{3,}", _norm(value))
        if token not in STOPWORDS and not token.isdigit()
    }


def _skill_ids_in_text(text: str) -> set[str]:
    normalized = _norm(text)
    found = set()
    for skill_id, _label, _category, terms in SKILL_TAXONOMY:
        if any(_norm(term) in normalized for term in terms):
            found.add(skill_id)
    return found


def score_cv_affinity(offer: dict, skills_profile: dict, cv_evidence: list[dict]) -> dict:
    """Puntaje determinístico 0-100 con pesos y evidencia explícitos."""
    title = _norm(offer.get("title"))
    description = _norm(offer.get("description"))
    job_text = f"{title} {description}"
    cv_skill_ids = {item.get("id") for item in skills_profile.get("skills", [])}
    required_skill_ids = _skill_ids_in_text(job_text)
    matched_ids = cv_skill_ids & required_skill_ids
    missing_ids = required_skill_ids - cv_skill_ids

    role_family = next(
        (family for family, patterns in ROLE_PATTERNS.items()
         if any(pattern in title for pattern in patterns)),
        None,
    )
    role_skill_ids = ROLE_SKILLS.get(role_family, set())
    role_score = 30.0 if role_skill_ids & cv_skill_ids else (5.0 if role_family is None else 6.0)
    if role_skill_ids and role_skill_ids & cv_skill_ids:
        role_score = min(30.0, 18.0 + 12.0 * len(role_skill_ids & cv_skill_ids) / max(1, len(role_skill_ids)))

    responsibility_ids = required_skill_ids & {
        "business_analysis", "requirements", "processes", "user_stories",
        "project_management", "digital_transformation", "continuity",
        "backlog_prioritization", "stakeholders",
    }
    responsibility_matches = responsibility_ids & cv_skill_ids
    responsibility_score = (
        25.0 * len(responsibility_matches) / len(responsibility_ids)
        if responsibility_ids else (15.0 if role_family in {"business", "project", "product"} else 5.0)
    )

    mining_offer = any(term in job_text for term in (
        "mineria", "minera", "minero", "faena", "codelco", "bhp", "escondida",
        "finning", "master drilling", "komatsu", "sandvik", "epiroc", "raise boring",
    ))
    if mining_offer:
        domain_score = 15.0 if cv_skill_ids & MINING_SKILLS else 5.0
    else:
        domain_score = 10.0

    technical_score = (
        15.0 * len(matched_ids) / len(required_skill_ids)
        if required_skill_ids else 5.0
    )

    evidence_text = " ".join(
        str(item.get("content") or item.get("text") or "") for item in cv_evidence
    )
    seniority_terms = ("jefe de operaciones", "jefe de", "senior", "lider", "responsable", "supervisor")
    seniority_score = 10.0 if any(term in _norm(evidence_text) for term in seniority_terms) else 6.0

    location = _norm(offer.get("location"))
    if not location:
        location_score = 3.0
    elif any(term in location for term in ("santiago", "region metropolitana", "rm", "remoto", "hibrido")):
        location_score = 5.0
    elif any(term in job_text for term in ("turno", "7x7", "4x3", "14x14", "por turnos")):
        location_score = 5.0
    else:
        location_score = 0.0

    components = {
        "funcion_y_cargo": round(role_score, 1),
        "responsabilidades": round(responsibility_score, 1),
        "dominio_industria": round(domain_score, 1),
        "competencias_tecnicas": round(technical_score, 1),
        "seniority": round(seniority_score, 1),
        "ubicacion_modalidad": round(location_score, 1),
    }
    score = max(0, min(100, round(sum(components.values()))))
    skill_labels = {skill_id: label for skill_id, label, _cat, _terms in SKILL_TAXONOMY}
    matched = [skill_labels[item] for item in sorted(matched_ids)]
    missing = [skill_labels[item] for item in sorted(missing_ids)]
    evidence_by_id = {item.get("id"): item for item in skills_profile.get("skills", [])}
    matched_evidence = []
    for skill_id in sorted(matched_ids):
        skill = evidence_by_id.get(skill_id, {})
        excerpts = skill.get("evidence") or []
        matched_evidence.append({
            "requirement": skill_labels[skill_id],
            "cv_evidence": excerpts[0].get("excerpt", "Competencia detectada en el CV") if excerpts else "Competencia detectada en el CV",
            "status": "cumple",
            "importance": "deseable",
        })
    return {
        "score": score,
        "components": components,
        "role_family": role_family,
        "matched_skills": matched,
        "missing_skills": missing,
        "matched_evidence": matched_evidence,
        "evidence_count": sum(
            1 for item in skills_profile.get("skills", [])
            if item.get("id") in matched_ids
        ),
        "method": "cv_evidence_weighted_v1",
    }


def build_learning_profile(history: list[dict]) -> dict:
    """Aprende preferencias de cargo/sector desde decisiones ya registradas."""
    positive = Counter()
    negative = Counter()
    positive_count = negative_count = 0
    for row in history:
        status = str(row.get("lifecycle_status") or "").upper()
        target = positive if status == "POSTULADO" else negative if status == "DESCARTADO" else None
        if target is None:
            continue
        if status == "POSTULADO":
            positive_count += 1
        else:
            negative_count += 1
        features = _tokens(row.get("title"))
        features.update(_tokens(row.get("sector_category")))
        target.update(features)
    return {
        "positive": dict(positive),
        "negative": dict(negative),
        "positive_examples": positive_count,
        "negative_examples": negative_count,
        "ready": positive_count + negative_count >= 3,
        "method": "user_decisions_token_feedback_v1",
    }


def score_learned_preference(offer: dict, profile: dict) -> dict:
    """Devuelve preferencia aprendida separada de la compatibilidad con el CV."""
    if not profile.get("ready"):
        return {"score": 50, "adjustment": 0, "examples": 0, "active": False}
    features = _tokens(offer.get("title"))
    features.update(_tokens(offer.get("sector_category")))
    positive, negative = profile.get("positive", {}), profile.get("negative", {})
    pos = sum(int(positive.get(token, 0)) for token in features)
    neg = sum(int(negative.get(token, 0)) for token in features)
    evidence = pos + neg
    if evidence == 0:
        adjustment = 0
    else:
        adjustment = max(-15, min(15, round(15 * (pos - neg) / (evidence + 2))))
    return {
        "score": max(0, min(100, 50 + adjustment)),
        "adjustment": adjustment,
        "examples": profile.get("positive_examples", 0) + profile.get("negative_examples", 0),
        "active": True,
    }


def record_learning_feedback(client: Any, *, user_id: str, offer: dict, status: str, reason: str | None = None) -> None:
    """Persiste el motivo de la decisión en raw_metadata, sin crear tablas."""
    metadata = dict(offer.get("raw_metadata") or {})
    metadata["learning_feedback"] = {
        "status": status,
        "label": "positive" if status == "POSTULADO" else "negative" if status == "DESCARTADO" else "neutral",
        "reason": (reason or "").strip()[:500] or None,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    client.table("job_offers").update({"raw_metadata": metadata}).eq(
        "id", offer["id"]
    ).eq("user_id", user_id).execute()
