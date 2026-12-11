"""Stage 5 opens after the Stage 4 boss and ends with a real final-boss victory."""

import pytest
from django.contrib.auth.models import User
from django.http import Http404
from django.urls import reverse

from apps.accounts.models import Player
from apps.game import services
from apps.game.generator import GeneratedQuestion
from apps.game.models import Battle, Monster, Stage

FINISHED = "You finished every stage!"


@pytest.fixture
def hero(db):
    user = User.objects.create_user(username="stage-five", password="dragon-castle-42")
    return Player.objects.create(user=user, hero="prince")


def win(player, monster):
    return Battle.objects.create(
        player=player,
        monster=monster,
        player_hp=100,
        player_max_hp=100,
        monster_hp=0,
        monster_max_hp=monster.max_hp,
        status=Battle.Status.WON,
    )


def defeat_bosses_through(player, stage_order):
    for order in range(1, stage_order + 1):
        win(player, Monster.objects.get(stage__order=order, is_boss=True))


def battle_page(client, battle):
    response = client.get(reverse("battle", kwargs={"battle_id": battle.pk}))
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.django_db
def test_migration_creates_mixed_castle():
    stage = Stage.objects.get(order=5)
    assert (stage.slug, stage.name, stage.operation) == (
        "mixed-castle",
        "Mixed Castle",
        "mixed",
    )
    rows = list(stage.monsters.order_by("order").values_list("name", "emoji", "is_boss", "max_hp"))
    assert rows == [
        ("Sprite", "🧚", False, 60),
        ("Knight", "🛡️", False, 80),
        ("Mage", "🧙", False, 100),
        ("Crown Hydra", "👑", True, 140),
    ]
    assert all(monster.question_params["op"] == "mixed" for monster in stage.monsters.all())
    assert len(stage.monsters.get(is_boss=True).question_params["pool"]) == 4


@pytest.mark.django_db
def test_stage_five_unlocks_only_after_the_stage_four_boss(hero):
    sprite = Monster.objects.get(name="Sprite")
    knight = Monster.objects.get(name="Knight")
    with pytest.raises(Http404):
        services.start_battle(hero.user, sprite.pk)
    defeat_bosses_through(hero, 3)
    assert not services.unlocked(hero, sprite)
    defeat_bosses_through(hero, 4)
    assert services.unlocked(hero, sprite)
    assert not services.unlocked(hero, knight)
    battle = services.start_battle(hero.user, sprite.pk)
    assert battle.monster == sprite
    assert battle.status == Battle.Status.ACTIVE


@pytest.mark.django_db
def test_stage_five_battle_rejects_a_repeated_prompt(hero, monkeypatch):
    defeat_bosses_through(hero, 4)
    sprite = Monster.objects.get(name="Sprite")
    battle = services.start_battle(hero.user, sprite.pk)
    first = battle.questions.get(answered_at__isnull=True)
    calls = {"n": 0}

    def fake(params, rng):
        assert params["op"] == "mixed"
        calls["n"] += 1
        if calls["n"] == 1:
            return GeneratedQuestion(first.prompt, 1, 1, "add", 2)
        return GeneratedQuestion("9 + 9", 9, 9, "add", 18)

    monkeypatch.setattr(services, "generate_question", fake)
    battle = services.answer_question(hero.user, battle.pk, first.pk, first.correct_answer)
    nxt = battle.questions.get(answered_at__isnull=True)
    assert calls["n"] == 2
    assert nxt.prompt == "9 + 9"
    assert nxt.prompt != first.prompt
    assert nxt.operation == "add"


@pytest.mark.django_db
def test_stage_five_boss_victory_pays_rewards_and_finishes_the_quest(client, hero):
    client.force_login(hero.user)
    defeat_bosses_through(hero, 4)
    for monster in Monster.objects.filter(stage__order=5, is_boss=False):
        win(hero, monster)
    hydra = Monster.objects.get(name="Crown Hydra")
    battle = services.start_battle(hero.user, hydra.pk)
    prompts = []
    while battle.status == Battle.Status.ACTIVE:
        question = battle.questions.get(answered_at__isnull=True)
        prompts.append(question.prompt)
        response = client.post(
            reverse("answer", kwargs={"battle_id": battle.pk}),
            {"question_id": question.pk, "answer": question.correct_answer},
        )
        assert response.status_code == 302
        battle.refresh_from_db()
        if len(prompts) > 20:
            raise AssertionError("Stage 5 boss battle did not end")
    assert len(prompts) >= 2
    assert all(previous != current for previous, current in zip(prompts, prompts[1:], strict=False))
    assert battle.status == Battle.Status.WON
    assert (battle.xp_awarded, battle.coins_awarded) == (hydra.xp_reward, hydra.coin_reward)
    assert (battle.xp_awarded, battle.coins_awarded) == (100, 40)
    hero.refresh_from_db()
    assert (hero.level, hero.xp, hero.coins) == (2, 0, 40)
    assert battle.leveled_up is True
    stored = set(battle.questions.values_list("operation", flat=True))
    assert stored <= {"add", "sub", "mul", "div"}
    for question in battle.questions.all():
        if question.operation == "sub":
            assert question.operand_a >= question.operand_b
            assert question.correct_answer == question.operand_a - question.operand_b
        if question.operation == "div":
            assert question.operand_b > 0
            assert question.operand_a == question.correct_answer * question.operand_b
    html = battle_page(client, battle)
    assert "Mixed Castle complete!" in html
    assert FINISHED in html
    assert "is unlocked" not in html
    assert "You earned 100 XP and 40 coins." in html
    assert services.unlocked_next_stage(hydra) is None


@pytest.mark.django_db
def test_final_message_is_only_for_the_stage_five_boss(client, hero):
    client.force_login(hero.user)
    sprite = Monster.objects.get(name="Sprite")
    sprite_win = win(hero, sprite)
    html = battle_page(client, sprite_win)
    assert FINISHED not in html
    assert "Mixed Castle complete!" not in html

    sphinx = Monster.objects.get(name="Sphinx")
    sphinx_win = win(hero, sphinx)
    html = battle_page(client, sphinx_win)
    assert "Division Desert complete!" in html
    assert "Mixed Castle is unlocked." in html
    assert FINISHED not in html

    stage = Stage.objects.create(order=6, slug="side-path", name="Side Path", operation="add")
    extra = Monster.objects.create(
        stage=stage,
        order=4,
        name="Side Boss",
        max_hp=140,
        attack=20,
        is_boss=True,
        xp_reward=100,
        coin_reward=40,
        question_params={"op": "add", "max_sum": 10},
    )
    extra_win = win(hero, extra)
    html = battle_page(client, extra_win)
    assert "Side Path complete!" in html
    assert "is unlocked" not in html
    assert FINISHED not in html
