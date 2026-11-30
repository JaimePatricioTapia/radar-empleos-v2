from src.evaluation.affinity_learning import (
    build_learning_profile,
    score_cv_affinity,
    score_learned_preference,
)


def test_cv_affinity_rewards_supported_business_analysis_skills():
    skills = {
        "skills": [
            {"id": "business_analysis"},
            {"id": "requirements"},
            {"id": "processes"},
            {"id": "sql"},
            {"id": "mining_operations"},
        ]
    }
    evidence = [{"content": "Jefe de operaciones mineras. Business Analyst, levantamiento de requerimientos, SQL."}]
    offer = {
        "title": "Business Analyst Minería",
        "description": "Responsable del análisis de negocio, levantamiento de requerimientos y mejora de procesos. Se requiere SQL.",
        "location": "Santiago, Chile",
    }
    result = score_cv_affinity(offer, skills, evidence)
    assert result["score"] >= 70
    assert "SQL" in result["matched_skills"]
    assert result["components"]["funcion_y_cargo"] > 0


def test_cv_affinity_does_not_confuse_mining_industry_with_cv_evidence():
    skills = {"skills": [{"id": "sql"}]}
    result = score_cv_affinity(
        {"title": "Prevencionista de Riesgos Mineros", "description": "Experiencia en prevención de riesgos y seguridad en faena.", "location": "Antofagasta"},
        skills,
        [{"content": "SQL intermedio"}],
    )
    assert result["components"]["dominio_industria"] == 5.0
    assert result["score"] < 70


def test_learning_requires_minimum_history_and_separates_preference():
    profile = build_learning_profile([
        {"title": "Business Analyst Minería", "sector_category": "MINERIA", "lifecycle_status": "POSTULADO"},
        {"title": "Analista Funcional Minería", "sector_category": "MINERIA", "lifecycle_status": "POSTULADO"},
        {"title": "Prevencionista", "sector_category": "MINERIA", "lifecycle_status": "DESCARTADO"},
    ])
    assert profile["ready"] is True
    learned = score_learned_preference(
        {"title": "Business Analyst Minería", "sector_category": "MINERIA"},
        profile,
    )
    assert learned["active"] is True
    assert learned["score"] > 50


def test_learning_is_inactive_with_insufficient_examples():
    profile = build_learning_profile([
        {"title": "Business Analyst", "lifecycle_status": "POSTULADO"},
        {"title": "Analista Funcional", "lifecycle_status": "DESCARTADO"},
    ])
    learned = score_learned_preference({"title": "Business Analyst"}, profile)
    assert learned == {"score": 50, "adjustment": 0, "examples": 0, "active": False}
