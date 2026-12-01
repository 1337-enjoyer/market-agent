from app.skills.registry import get_skill, list_skills, skill

# Импорт модулей регистрирует скиллы в реестре.
from app.skills import (  # noqa: F401,E402
    anomaly_detection,
    categorization,
    clarification,
    enrichment,
    extraction,
    persistence,
)

__all__ = ["skill", "get_skill", "list_skills"]
