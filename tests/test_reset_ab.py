from io import StringIO

import pytest
from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps.abtest.models import ABVisitor
from apps.accounts.models import Player
from apps.game.models import Battle, Monster

PAGE = "/f48c8ec"
STATS = f"{PAGE}/stats"


def reset_ab(*args):
    return call_command("reset_ab", *args, stdout=StringIO())


@pytest.mark.django_db
class TestResetAb:
    def test_refuses_without_yes(self):
        ABVisitor.objects.create(variant="kudos")
        with pytest.raises(CommandError, match="--yes"):
            reset_ab()
        assert ABVisitor.objects.count() == 1

    def test_yes_clears_counts_and_keeps_game_progress(self, client):
        user = User.objects.create_user("kid", password="kid-pass-long-99")
        player = Player.objects.create(user=user, hero=Player.Hero.PRINCE, level=2, xp=10, coins=5)
        slime = Monster.objects.get(stage__order=1, order=1)
        Battle.objects.create(
            player=player,
            monster=slime,
            player_hp=100,
            player_max_hp=100,
            monster_hp=0,
            monster_max_hp=slime.max_hp,
            status=Battle.Status.WON,
        )
        now = timezone.now()
        ABVisitor.objects.bulk_create(
            [
                ABVisitor(variant="kudos", clicked_at=now),
                ABVisitor(variant="kudos"),
                ABVisitor(variant="thanks", clicked_at=now),
            ]
        )
        assert client.get(STATS).json() == {
            "preferred": "thanks",
            "kudos": {"impressions": 2, "clicks": 1},
            "thanks": {"impressions": 1, "clicks": 1},
        }

        reset_ab("--yes")

        assert not ABVisitor.objects.exists()
        assert client.get(STATS).json() == {
            "preferred": "kudos",
            "kudos": {"impressions": 0, "clicks": 0},
            "thanks": {"impressions": 0, "clicks": 0},
        }
        player.refresh_from_db()
        assert User.objects.get(username="kid") == user
        assert (player.level, player.xp, player.coins) == (2, 10, 5)
        assert Battle.objects.filter(player=player, status=Battle.Status.WON).count() == 1

    def test_page_still_assigns_a_variant_after_reset(self, client):
        ABVisitor.objects.create(variant="thanks", clicked_at=timezone.now())
        reset_ab("--yes")

        response = client.get(PAGE)
        assert response.status_code == 200
        assert response.content.count(b'id="abtest"') == 1
        assert b">kudos</button>" in response.content or b">thanks</button>" in response.content
        assert ABVisitor.objects.count() == 1
        stats = client.get(STATS).json()
        assert stats["kudos"]["impressions"] + stats["thanks"]["impressions"] == 1

    def test_rerun_on_empty_table_is_safe(self):
        reset_ab("--yes")
        reset_ab("--yes")
        assert not ABVisitor.objects.exists()
