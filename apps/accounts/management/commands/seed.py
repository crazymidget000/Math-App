import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Player
from apps.game.content import ensure_later_stages
from apps.game.models import Battle, Monster, Stage
from apps.game.rules import hero_max_hp

PASSWORD_VARS = ("SEED_GRADER_PASSWORD", "SEED_ADMIN_PASSWORD")
GRADER_PRO_LEVEL = 5
CLEARED_STAGE_LIMIT = 4


class Command(BaseCommand):
    help = "Create grader accounts and any missing Stage 2–5 content. Safe to run repeatedly."

    @transaction.atomic
    def handle(self, *args, **options):
        missing = [name for name in PASSWORD_VARS if not os.environ.get(name)]
        if missing:
            raise CommandError(f"Set {' and '.join(missing)} first.")

        grader = self.upsert_user("grader", os.environ["SEED_GRADER_PASSWORD"], is_admin=False)
        Player.objects.get_or_create(user=grader, defaults={"hero": Player.Hero.PRINCESS})

        pro = self.upsert_user("grader-pro", os.environ["SEED_GRADER_PASSWORD"], is_admin=False)
        pro_player, _ = Player.objects.get_or_create(
            user=pro,
            defaults={"hero": Player.Hero.PRINCESS, "level": GRADER_PRO_LEVEL},
        )

        self.upsert_user("admin", os.environ["SEED_ADMIN_PASSWORD"], is_admin=True)
        ensure_later_stages(Stage, Monster)
        self.ensure_grader_pro_clears(pro_player)

        self.stdout.write(self.style.SUCCESS("Seed complete."))

    def upsert_user(self, username, password, is_admin):
        user, created = get_user_model().objects.update_or_create(
            username=username,
            defaults={"is_staff": is_admin, "is_superuser": is_admin, "is_active": True},
        )
        # Re-hashing an unchanged password would log out everyone using this account.
        if created or not user.check_password(password):
            user.set_password(password)
            user.save(update_fields=["password"])
        self.stdout.write(f"{'Created' if created else 'Updated'}: {username}")
        return user

    def ensure_grader_pro_clears(self, player):
        """One won battle per Stage 1–4 monster, including bosses, so later stages open normally."""
        monsters = list(
            Monster.objects.filter(stage__order__lte=CLEARED_STAGE_LIMIT).order_by(
                "stage__order", "order"
            )
        )
        already = set(
            Battle.objects.filter(
                player=player, monster__in=monsters, status=Battle.Status.WON
            ).values_list("monster_id", flat=True)
        )
        hp = hero_max_hp(player.level)
        now = timezone.now()
        Battle.objects.bulk_create(
            [
                Battle(
                    player=player,
                    monster=monster,
                    player_hp=hp,
                    player_max_hp=hp,
                    monster_hp=0,
                    monster_max_hp=monster.max_hp,
                    status=Battle.Status.WON,
                    ended_at=now,
                )
                for monster in monsters
                if monster.pk not in already
            ]
        )
