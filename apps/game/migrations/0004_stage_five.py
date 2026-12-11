"""Frozen Stage 5 rows.

This migration does not import application code. Editing apps.game.content
later must not change rows this migration already inserts.
"""

from django.db import migrations


def seed_stage_five(apps, schema_editor):
    alias = schema_editor.connection.alias
    Stage = apps.get_model("game", "Stage")
    Monster = apps.get_model("game", "Monster")
    stage, _ = Stage.objects.using(alias).get_or_create(
        order=5,
        defaults={"slug": "mixed-castle", "name": "Mixed Castle", "operation": "mixed"},
    )
    monsters = [
        (
            "Sprite",
            "🧚",
            60,
            15,
            40,
            10,
            {
                "op": "mixed",
                "pool": [
                    {"op": "add", "max_sum": 10},
                    {"op": "sub", "max_a": 10},
                    {"op": "mul", "factors": [2, 5, 10], "other_max": 10},
                    {"op": "div", "divisors": [2, 5, 10], "quotient_max": 10},
                ],
            },
        ),
        (
            "Knight",
            "🛡️",
            80,
            15,
            50,
            15,
            {
                "op": "mixed",
                "pool": [
                    {"op": "add", "max_sum": 20},
                    {"op": "sub", "max_a": 20},
                    {"op": "mul", "factors": [3, 4, 6], "other_max": 10},
                    {"op": "div", "divisors": [3, 4, 6], "quotient_max": 10},
                ],
            },
        ),
        (
            "Mage",
            "🧙",
            100,
            15,
            60,
            20,
            {
                "op": "mixed",
                "pool": [
                    {"op": "add", "a_range": [10, 99], "b_range": [1, 9]},
                    {"op": "sub", "a_range": [20, 99], "b_range": [1, 9]},
                    {"op": "mul", "factors": [7, 8, 9], "other_max": 10},
                    {"op": "div", "divisors": [7, 8, 9], "quotient_max": 10},
                ],
            },
        ),
        (
            "Crown Hydra",
            "👑",
            140,
            20,
            100,
            40,
            {
                "op": "mixed",
                "pool": [
                    {"op": "add", "a_range": [10, 99], "b_range": [10, 99], "max_sum": 100},
                    {"op": "sub", "a_range": [20, 100], "b_range": [10, 99]},
                    {"op": "mul", "a_range": [2, 10], "b_range": [2, 10]},
                    {"op": "div", "divisors": [2, 3, 4, 5, 6, 7, 8, 9], "quotient_max": 10},
                ],
            },
        ),
    ]
    for order, (name, emoji, hp, attack, xp, coins, params) in enumerate(monsters, 1):
        Monster.objects.using(alias).get_or_create(
            stage=stage,
            order=order,
            defaults={
                "name": name,
                "emoji": emoji,
                "max_hp": hp,
                "attack": attack,
                "xp_reward": xp,
                "coin_reward": coins,
                "question_params": params,
                "is_boss": order == 4,
            },
        )


class Migration(migrations.Migration):
    dependencies = [("game", "0003_stages_two_to_four")]
    operations = [migrations.RunPython(seed_stage_five, migrations.RunPython.noop)]
