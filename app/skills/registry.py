"""Реестр скиллов.

Скилл — переиспользуемая корутина, зарегистрированная по имени.
Агенты вызывают скиллы через ``get_skill(name)`` и не знают их реализацию.
"""
from typing import Any, Awaitable, Callable

SkillFn = Callable[..., Awaitable[Any]]

_SKILLS: dict[str, SkillFn] = {}


def skill(name: str) -> Callable[[SkillFn], SkillFn]:
    """Декоратор регистрации скилла под указанным именем."""

    def _register(fn: SkillFn) -> SkillFn:
        if name in _SKILLS:
            raise ValueError(f"Скилл '{name}' уже зарегистрирован")
        _SKILLS[name] = fn
        return fn

    return _register


def get_skill(name: str) -> SkillFn:
    try:
        return _SKILLS[name]
    except KeyError:
        raise KeyError(
            f"Неизвестный скилл: {name}. Доступны: {sorted(_SKILLS)}"
        ) from None


def list_skills() -> list[str]:
    return sorted(_SKILLS)
