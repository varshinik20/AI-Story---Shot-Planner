"""CORS_ORIGINS must parse from both JSON-array and comma-separated environment values."""

import pytest

from app.config import Settings


@pytest.mark.parametrize(
    "raw",
    [
        "https://a.vercel.app,https://b.vercel.app",
        '["https://a.vercel.app","https://b.vercel.app"]',
        " https://a.vercel.app , https://b.vercel.app ",
    ],
)
def test_cors_origins_env_formats(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("CORS_ORIGINS", raw)
    assert Settings().CORS_ORIGINS == ["https://a.vercel.app", "https://b.vercel.app"]


def test_single_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://ai-story-shot-planner.vercel.app")
    assert Settings().CORS_ORIGINS == ["https://ai-story-shot-planner.vercel.app"]
