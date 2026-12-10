"""Playwright browser tests (S4-3): the A/B test page and a full Stage 1 battle.

Everything runs against pytest-django's `live_server`, which serves the isolated test
database, never staging or production. OpenRouter stays blocked by tests/conftest.py.

Run only these:   pytest -m e2e
Skip these:       pytest -m "not e2e"
"""

from importlib import import_module
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from playwright.sync_api import expect

from apps.abtest.models import ABVisitor
from apps.accounts.models import Player
from apps.game.models import Battle, Monster, Question

# live_server needs real commits, so these are transactional tests. pytest-django runs them
# after all other database tests, and each one flushes the database when it finishes.
pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]

AB_PAGE = "/f48c8ec"
AB_STATS = "/f48c8ec/stats"
PASSWORD = "Quest-e2e-pass-9271"
# Slime has 60 HP and every correct answer deals at least 20, so a win takes 2–3 answers.
MAX_TURNS = 10


@pytest.fixture
def site(live_server):
    """Base URL of the local test server, after proving it is not a real environment."""
    assert urlparse(live_server.url).hostname in ("localhost", "127.0.0.1")
    db_name = str(connection.settings_dict["NAME"])
    assert db_name.startswith("test_") or "memory" in db_name, db_name
    return live_server.url


@pytest.fixture
def first_monster(transactional_db):
    # An earlier transactional test may have flushed the migration-seeded content, so seed
    # Stage 1 again (same approach as tests/test_battle_concurrency.py). It is idempotent.
    import_module("apps.game.migrations.0002_stage_one_content").seed_stage_one(
        apps, SimpleNamespace(connection=connection)
    )
    return Monster.objects.select_related("stage").get(stage__order=1, order=1)


def active_question(battle_id):
    return Question.objects.get(battle_id=battle_id, answered_at__isnull=True)


def battle_id_from(url):
    # /battle/<id>/
    return int(urlparse(url).path.strip("/").split("/")[-1])


def monster_hp(page):
    return int(page.locator("#monster-hp").get_attribute("value"))


# ---- A/B test page --------------------------------------------------------------


def test_ab_page_assigns_stable_variant_and_counts_once(site, new_context):
    page = new_context().new_page()

    response = page.goto(site + AB_PAGE)
    assert response.status == 200
    button = page.locator("button#abtest")
    expect(button).to_have_count(1)
    variant = button.inner_text()
    assert variant in ("kudos", "thanks")  # exact, lowercase
    assert ABVisitor.objects.count() == 1
    visitor = ABVisitor.objects.get()
    assert visitor.variant == variant

    # Same browser, reload: same variant, still one impression.
    assert page.reload().status == 200
    expect(button).to_have_text(variant)
    assert ABVisitor.objects.count() == 1

    # Two clicks count as one; each click redirects back to the page.
    for _ in range(2):
        with page.expect_navigation():
            button.click()
        expect(button).to_have_text(variant)
    visitor.refresh_from_db()
    assert visitor.clicked_at is not None
    assert ABVisitor.objects.count() == 1
    assert ABVisitor.objects.filter(clicked_at__isnull=False).count() == 1

    # A fresh browser context has no cookie, so it is a new visitor.
    other = new_context().new_page()
    assert other.goto(site + AB_PAGE).status == 200
    other_variant = other.locator("button#abtest").inner_text()
    assert other_variant in ("kudos", "thanks")
    assert ABVisitor.objects.count() == 2
    second = ABVisitor.objects.exclude(pk=visitor.pk).get()
    assert second.visitor_id != visitor.visitor_id
    assert second.variant == other_variant
    assert second.clicked_at is None

    stats_response = other.request.get(site + AB_STATS)
    assert stats_response.status == 200
    stats = stats_response.json()
    expected = {"kudos": {"impressions": 0, "clicks": 0}, "thanks": {"impressions": 0, "clicks": 0}}
    expected[variant]["impressions"] += 1
    expected[variant]["clicks"] += 1
    expected[other_variant]["impressions"] += 1
    # The clicked variant always has the higher click-through rate here.
    assert stats == {"preferred": variant, **expected}


# ---- Full Stage 1 battle with htmx ------------------------------------------------


def test_signup_and_win_first_stage_one_battle_without_reloading(site, new_context, first_monster):
    page = new_context().new_page()

    page.goto(site + "/accounts/signup/")
    page.fill("input[name=username]", "e2e-hero")
    page.fill("input[name=password1]", PASSWORD)
    page.fill("input[name=password2]", PASSWORD)
    page.check("input[name=hero][value=princess]")
    page.get_by_role("button", name="Start my quest").click()
    page.wait_for_url(site + "/play/")
    player = Player.objects.get(user__username="e2e-hero")
    assert player.hero == "princess"

    page.get_by_role("button", name=f"Battle {first_monster.name}").click()
    page.wait_for_url("**/battle/*/")
    battle_url = page.url
    battle_id = battle_id_from(battle_url)
    assert Battle.objects.get(pk=battle_id).monster_id == first_monster.pk

    # Any full page load would wipe this marker and count a main-frame navigation.
    page.evaluate("window.__noReload = true")
    navigations = []
    page.on("framenavigated", lambda frame: frame == page.main_frame and navigations.append(1))

    for _ in range(MAX_TURNS):
        question = active_question(battle_id)
        hp_before = monster_hp(page)
        page.fill("input[name=answer]", str(question.correct_answer))
        page.get_by_role("button", name="Attack!").click()
        expect(page.locator("#monster-hp")).not_to_have_attribute("value", str(hp_before))
        assert page.evaluate("window.__noReload") is True
        if Battle.objects.get(pk=battle_id).status != Battle.Status.ACTIVE:
            break
        # The swapped-in fragment shows the next question.
        expect(page.locator("input[name=question_id]")).not_to_have_value(str(question.pk))

    expect(page.get_by_role("heading", name="Victory!")).to_be_visible()
    assert page.url == battle_url
    assert navigations == []
    assert page.evaluate("window.__noReload") is True

    battle = Battle.objects.get(pk=battle_id)
    assert battle.status == Battle.Status.WON
    assert battle.monster_hp == 0
    assert battle.questions.filter(is_correct=False).count() == 0
    player.refresh_from_db()
    assert player.xp + (player.level - 1) * 100 >= first_monster.xp_reward
    assert player.coins == first_monster.coin_reward


# ---- JavaScript off: plain form posts --------------------------------------------


def test_answer_works_with_javascript_disabled(site, new_context, first_monster):
    user = get_user_model().objects.create_user("e2e-nojs", password=PASSWORD)
    Player.objects.create(user=user, hero="prince")
    page = new_context(java_script_enabled=False).new_page()

    page.goto(site + "/accounts/login/")
    page.fill("input[name=username]", "e2e-nojs")
    page.fill("input[name=password]", PASSWORD)
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url(site + "/play/")

    page.get_by_role("button", name=f"Battle {first_monster.name}").click()
    page.wait_for_url("**/battle/*/")
    battle_url = page.url
    battle_id = battle_id_from(battle_url)
    question = active_question(battle_id)
    assert monster_hp(page) == first_monster.max_hp

    page.fill("input[name=answer]", str(question.correct_answer))
    with page.expect_response(lambda r: r.url.endswith("/answer/")) as answer_info:
        page.get_by_role("button", name="Attack!").click()
    assert answer_info.value.status == 302
    page.wait_for_url(battle_url)

    battle = Battle.objects.get(pk=battle_id)
    assert battle.monster_hp < first_monster.max_hp
    assert monster_hp(page) == battle.monster_hp
    expect(page.locator("label[for=monster-hp]")).to_contain_text(
        f"Monster HP: {battle.monster_hp} / {first_monster.max_hp}"
    )
    question.refresh_from_db()
    assert question.is_correct is True
