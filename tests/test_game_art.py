from types import SimpleNamespace

from apps.game.templatetags import game_art


def test_missing_monster_art_returns_empty_string():
    assert game_art.monster_art(SimpleNamespace(name="No Such Beast")) == ""


def test_missing_hero_art_returns_empty_string():
    assert game_art.hero_art("no-such-hero") == ""


def test_monster_art_path_uses_slugified_name(monkeypatch):
    seen = []
    monkeypatch.setattr(game_art, "_art_url", lambda path: seen.append(path) or "/static/x.png")
    assert game_art.monster_art(SimpleNamespace(name="Meadow Dragon")) == "/static/x.png"
    assert seen == ["img/monsters/meadow-dragon.png"]


def test_hero_art_path(monkeypatch):
    seen = []
    monkeypatch.setattr(game_art, "_art_url", lambda path: seen.append(path) or "/static/y.png")
    assert game_art.hero_art("princess") == "/static/y.png"
    assert seen == ["img/heroes/princess.png"]
