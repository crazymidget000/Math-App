import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.utils import timezone

from apps.accounts.models import Player
from apps.game.models import Battle, Monster, Question, Stage
from apps.game.services import stage_accuracy

PASSWORD = "dragon-castle-42"


@pytest.fixture
def player():
    user = User.objects.create_user(username="brave_kid", password=PASSWORD)
    return Player.objects.create(user=user, hero=Player.Hero.PRINCESS, level=3, xp=40, coins=17)


def monster_for(stage, name):
    return Monster.objects.create(
        stage=stage,
        order=stage.monsters.count() + 1,
        name=name,
        max_hp=60,
        xp_reward=40,
        coin_reward=10,
        question_params={"op": "add", "max_sum": 10},
    )


def battle(player, monster, status):
    return Battle.objects.create(
        player=player,
        monster=monster,
        player_hp=10,
        player_max_hp=100,
        monster_hp=10,
        monster_max_hp=60,
        status=status,
    )


def ask(battle, correct=None):
    answered = correct is not None
    return Question.objects.create(
        battle=battle,
        prompt="2 + 2",
        operand_a=2,
        operand_b=2,
        operation="add",
        correct_answer=4,
        player_answer=(4 if correct else 0) if answered else None,
        is_correct=correct if answered else None,
        answered_at=timezone.now() if answered else None,
    )


@pytest.mark.django_db
class TestProfileAccess:
    def test_anonymous_get_redirects_to_login(self, client):
        response = client.get("/profile/")
        assert response.status_code == 302
        assert response.url == "/accounts/login/?next=/profile/"

    def test_anonymous_head_redirects_to_login(self, client):
        response = client.head("/profile/")
        assert response.status_code == 302
        assert response.url == "/accounts/login/?next=/profile/"

    def test_post_is_rejected_without_changing_data(self, client, player):
        rival = Player.objects.create(
            user=User.objects.create_user(username="other_hero", password=PASSWORD),
            hero=Player.Hero.PRINCE,
            coins=9191,
        )
        client.force_login(player.user)
        before = (player.level, player.xp, player.coins)
        response = client.post(
            "/profile/", {"player": rival.pk, "coins": 9191, "level": 9, "xp": 50}
        )
        assert response.status_code == 405
        player.refresh_from_db()
        rival.refresh_from_db()
        assert (player.level, player.xp, player.coins) == before
        assert rival.coins == 9191
        body = response.content.decode()
        assert "9191" not in body
        assert "other_hero" not in body

    def test_anonymous_post_is_rejected(self, client):
        assert client.post("/profile/").status_code == 405

    def test_post_without_csrf_token_is_forbidden(self, db):
        guarded = Client(enforce_csrf_checks=True)
        assert guarded.post("/profile/", {"player": 1, "coins": 9191}).status_code == 403

    def test_post_with_valid_csrf_is_method_not_allowed(self, player):
        rival = Player.objects.create(
            user=User.objects.create_user(username="posted_rival", password=PASSWORD),
            hero=Player.Hero.PRINCE,
            level=9,
            xp=50,
            coins=9191,
        )
        guarded = Client(enforce_csrf_checks=True)
        guarded.force_login(player.user)
        guarded.get("/profile/")
        token = guarded.cookies["csrftoken"].value
        before = (player.level, player.xp, player.coins)
        response = guarded.post(
            "/profile/",
            {"csrfmiddlewaretoken": token, "player": rival.pk, "coins": 9191, "level": 9},
        )
        assert response.status_code == 405
        player.refresh_from_db()
        rival.refresh_from_db()
        assert (player.level, player.xp, player.coins) == before
        assert (rival.level, rival.xp, rival.coins) == (9, 50, 9191)
        body = response.content.decode()
        assert "9191" not in body
        assert "posted_rival" not in body

    def test_authenticated_head_is_allowed(self, client, player):
        client.force_login(player.user)
        assert client.head("/profile/").status_code == 200

    def test_user_without_a_player_sees_a_safe_page(self, client, player):
        stranger = User.objects.create_user(username="no_hero", password=PASSWORD)
        client.force_login(stranger)
        response = client.get(f"/profile/?player={player.pk}")
        content = response.content.decode()
        assert response.status_code == 200
        assert "Create a hero to start battling monsters." in content
        assert "17 coins" not in content
        assert "Princess" not in content


@pytest.mark.django_db
class TestProfilePage:
    def test_shows_hero_level_xp_threshold_and_coins(self, client, player):
        client.force_login(player.user)
        response = client.get("/profile/")
        content = response.content.decode()
        assert response.status_code == 200
        assert "👸" in content
        assert "Princess" in content
        assert "Level 3" in content
        assert "XP: 40 / 300" in content
        assert 'id="xp-progress"' in content
        assert 'value="40"' in content
        assert 'max="300"' in content
        assert "17 coins" in content

    def test_profile_link_is_in_authenticated_navigation(self, client, player):
        anonymous = client.get("/")
        assert 'href="/profile/"' not in anonymous.content.decode()
        client.force_login(player.user)
        play = client.get("/play/")
        profile = client.get("/profile/")
        assert 'href="/profile/"' in play.content.decode()
        assert 'href="/profile/"' in profile.content.decode()
        assert ">Profile<" in profile.content.decode()

    def test_empty_history_lists_every_stage_without_a_percentage(self, client, player):
        client.force_login(player.user)
        response = client.get("/profile/")
        content = response.content.decode()
        names = list(Stage.objects.order_by("order").values_list("name", flat=True))
        assert names
        assert [content.index(name) for name in names] == sorted(
            content.index(name) for name in names
        )
        assert content.count("No answers yet") == len(names)
        assert "correct ·" not in content

    def test_accuracy_includes_every_outcome_and_skips_unanswered(self, client, player):
        meadow = Stage.objects.get(order=1)
        swamp = Stage.objects.get(order=2)
        meadow_monster = monster_for(meadow, "Practice Slime")
        swamp_monster = monster_for(swamp, "Practice Toad")
        ask(battle(player, meadow_monster, Battle.Status.WON), correct=True)
        ask(battle(player, meadow_monster, Battle.Status.LOST), correct=False)
        fled = battle(player, meadow_monster, Battle.Status.FLED)
        ask(fled, correct=True)
        ask(fled, correct=None)
        ask(battle(player, swamp_monster, Battle.Status.LOST), correct=False)
        ask(battle(player, swamp_monster, Battle.Status.LOST), correct=False)

        rival = Player.objects.create(
            user=User.objects.create_user(username="rival", password=PASSWORD),
            hero=Player.Hero.PRINCE,
            coins=9191,
        )
        for _ in range(4):
            ask(battle(rival, meadow_monster, Battle.Status.WON), correct=True)

        client.force_login(player.user)
        response = client.get(f"/profile/?player={rival.pk}")
        content = response.content.decode()
        assert "2 / 3 correct · 67%" in content
        assert "0 / 2 correct · 0%" in content
        assert "9191" not in content
        assert "4 / 4" not in content
        assert "rival" not in content

    def test_dynamic_stage_appears_after_seeded_stages(self, client, player):
        next_order = Stage.objects.order_by("-order").values_list("order", flat=True).first() + 1
        extra = Stage.objects.create(
            order=next_order,
            slug=f"extra-stage-{next_order}",
            name="Extra Review",
            operation="mixed",
        )
        ask(battle(player, monster_for(extra, "Review Sprite"), Battle.Status.WON), correct=True)
        client.force_login(player.user)
        content = client.get("/profile/").content.decode()
        names = list(Stage.objects.order_by("order").values_list("name", flat=True))
        assert "Mixed Castle" in names
        assert names[-1] == "Extra Review"
        assert [content.index(name) for name in names] == sorted(
            content.index(name) for name in names
        )
        assert "1 / 1 correct · 100%" in content


@pytest.mark.django_db
def test_stage_accuracy_uses_one_aggregation(player, django_assert_num_queries):
    meadow = Stage.objects.get(order=1)
    ask(battle(player, monster_for(meadow, "Counted Slime"), Battle.Status.WON), correct=True)
    with django_assert_num_queries(2):
        rows = stage_accuracy(player)
    meadow_row = next(row for row in rows if row["stage"].order == 1)
    assert (meadow_row["correct"], meadow_row["answered"], meadow_row["percent"]) == (1, 1, 100)
    untouched = next(row for row in rows if row["stage"].order == 2)
    assert (untouched["correct"], untouched["answered"], untouched["percent"]) == (0, 0, None)
