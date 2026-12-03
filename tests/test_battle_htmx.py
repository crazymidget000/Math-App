"""Answering a battle question works with htmx (partial) and without it (redirect)."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.accounts.models import Player
from apps.game import services
from apps.game.models import Monster, Stage

HTMX = {"HTTP_HX_REQUEST": "true"}


@pytest.fixture
def monster(db):
    # get_or_create: the test database may already contain seeded stages and monsters.
    stage, _ = Stage.objects.get_or_create(
        order=1,
        defaults={"slug": "addition", "name": "Addition Meadow", "operation": "add"},
    )
    monster, _ = Monster.objects.get_or_create(
        stage=stage,
        order=1,
        defaults={
            "name": "Slime",
            "max_hp": 60,
            "xp_reward": 10,
            "coin_reward": 5,
            "question_params": {"op": "add", "max_sum": 10},
        },
    )
    return monster


def make_user(name):
    user = get_user_model().objects.create_user(name, password="pw-12345-test")
    Player.objects.get_or_create(user=user, defaults={"hero": "prince"})
    return user


@pytest.fixture
def user(db):
    return make_user("hero1")


@pytest.fixture
def battle(user, monster):
    return services.start_battle(user, monster.pk)


def answer_url(battle):
    return reverse("answer", kwargs={"battle_id": battle.pk})


def battle_url(battle):
    return reverse("battle", kwargs={"battle_id": battle.pk})


def current_question(battle):
    return battle.questions.filter(answered_at__isnull=True).first()


def template_names(response):
    return [t.name for t in response.templates]


# ---- With htmx: returns only the HTML fragment ---------------------------------


def test_htmx_answer_returns_partial_only(client, user, battle):
    client.force_login(user)
    q = current_question(battle)
    response = client.post(
        answer_url(battle), {"question_id": q.pk, "answer": q.correct_answer}, **HTMX
    )
    assert response.status_code == 200
    names = template_names(response)
    assert "game/_battle_state.html" in names
    assert "game/battle.html" not in names
    assert "<html" not in response.content.decode().lower()


def test_htmx_invalid_answer_rerenders_partial_and_records_nothing(client, user, battle):
    client.force_login(user)
    q = current_question(battle)
    response = client.post(answer_url(battle), {"question_id": q.pk, "answer": "abc"}, **HTMX)
    assert response.status_code == 200
    assert "game/_battle_state.html" in template_names(response)
    assert battle.questions.filter(answered_at__isnull=False).count() == 0


# ---- Without htmx (JavaScript off): normal form post, then redirect ------------


def test_plain_answer_redirects_back_to_battle(client, user, battle):
    client.force_login(user)
    q = current_question(battle)
    response = client.post(answer_url(battle), {"question_id": q.pk, "answer": q.correct_answer})
    assert response.status_code == 302
    assert response["Location"] == battle_url(battle)
    page = client.get(battle_url(battle))
    assert page.status_code == 200
    assert "game/battle.html" in template_names(page)
    assert "<html" in page.content.decode().lower()


# ---- Game effects are the same on both paths -----------------------------------


@pytest.mark.parametrize("headers", [{}, HTMX], ids=["plain", "htmx"])
def test_correct_answer_damages_monster(client, user, battle, headers):
    client.force_login(user)
    q = current_question(battle)
    client.post(answer_url(battle), {"question_id": q.pk, "answer": q.correct_answer}, **headers)
    battle.refresh_from_db()
    assert battle.monster_hp < battle.monster_max_hp
    assert battle.player_hp == battle.player_max_hp


@pytest.mark.parametrize("headers", [{}, HTMX], ids=["plain", "htmx"])
def test_wrong_answer_damages_hero(client, user, battle, headers):
    client.force_login(user)
    q = current_question(battle)
    client.post(
        answer_url(battle), {"question_id": q.pk, "answer": q.correct_answer + 1}, **headers
    )
    battle.refresh_from_db()
    q.refresh_from_db()
    assert q.is_correct is False
    assert battle.player_hp < battle.player_max_hp
    assert battle.monster_hp == battle.monster_max_hp


def test_double_submit_counts_once(client, user, battle):
    client.force_login(user)
    q = current_question(battle)
    data = {"question_id": q.pk, "answer": q.correct_answer}
    client.post(answer_url(battle), data, **HTMX)
    battle.refresh_from_db()
    hp_after_first = battle.monster_hp
    client.post(answer_url(battle), data, **HTMX)
    battle.refresh_from_db()
    assert battle.monster_hp == hp_after_first
    assert battle.questions.filter(answered_at__isnull=False).count() == 1


# ---- Access rules ---------------------------------------------------------------


@pytest.mark.parametrize("headers", [{}, HTMX], ids=["plain", "htmx"])
def test_other_player_cannot_answer(client, battle, headers):
    client.force_login(make_user("intruder"))
    q = current_question(battle)
    response = client.post(
        answer_url(battle), {"question_id": q.pk, "answer": q.correct_answer}, **headers
    )
    assert response.status_code == 404


def test_logged_out_user_is_sent_to_login(client, battle):
    q = current_question(battle)
    response = client.post(answer_url(battle), {"question_id": q.pk, "answer": 1}, **HTMX)
    assert response.status_code == 302
    assert "login" in response["Location"]


# ---- A defeated monster cannot be re-battled, so no "Play again" after a win ---


def test_won_battle_does_not_offer_play_again(client, user, battle):
    client.force_login(user)
    battle.status, battle.monster_hp = "won", 0
    battle.save()
    page = client.get(battle_url(battle))
    assert page.status_code == 200
    assert "Play again" not in page.content.decode()


def test_fled_battle_still_offers_play_again(client, user, battle):
    client.force_login(user)
    battle.status = "fled"
    battle.save()
    page = client.get(battle_url(battle))
    assert "Play again" in page.content.decode()
