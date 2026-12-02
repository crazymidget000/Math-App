"""Frozen Stage 2–4 rows.

This migration does not import application code. Editing apps.game.content
later must not change rows this migration already inserts.
"""

from django.db import migrations


def seed_later_stages(apps, schema_editor):
    alias = schema_editor.connection.alias
    Stage = apps.get_model("game", "Stage")
    Monster = apps.get_model("game", "Monster")
    stages = [
        (
            2,
            "subtraction-swamp",
            "Subtraction Swamp",
            "sub",
            [
                ("Frog", "🐸", 60, 15, 40, 10, {"op": "sub", "max_a": 10}),
                ("Snake", "🐍", 80, 15, 50, 15, {"op": "sub", "max_a": 20}),
                (
                    "Crocodile",
                    "🐊",
                    100,
                    15,
                    60,
                    20,
                    {"op": "sub", "a_range": [20, 99], "b_range": [1, 9]},
                ),
                (
                    "Swamp Dragon",
                    "🐲",
                    140,
                    20,
                    100,
                    40,
                    {"op": "sub", "a_range": [20, 100], "b_range": [10, 99]},
                ),
            ],
        ),
        (
            3,
            "multiplication-mountain",
            "Multiplication Mountain",
            "mul",
            [
                ("Hawk", "🦅", 60, 15, 40, 10, {"op": "mul", "factors": [2, 5, 10], "other_max": 10}),
                ("Goat", "🐐", 80, 15, 50, 15, {"op": "mul", "factors": [3, 4, 6], "other_max": 10}),
                ("Bear", "🐻", 100, 15, 60, 20, {"op": "mul", "factors": [7, 8, 9], "other_max": 10}),
                ("Yeti", "🧊", 140, 20, 100, 40, {"op": "mul", "a_range": [2, 10], "b_range": [2, 10]}),
            ],
        ),
        (
            4,
            "division-desert",
            "Division Desert",
            "div",
            [
                ("Beetle", "🪲", 60, 15, 40, 10, {"op": "div", "divisors": [2, 5, 10], "quotient_max": 10}),
                ("Camel", "🐫", 80, 15, 50, 15, {"op": "div", "divisors": [3, 4, 6], "quotient_max": 10}),
                ("Scorpion", "🦂", 100, 15, 60, 20, {"op": "div", "divisors": [7, 8, 9], "quotient_max": 10}),
                (
                    "Sphinx",
                    "🦁",
                    140,
                    20,
                    100,
                    40,
                    {"op": "div", "divisors": [2, 3, 4, 5, 6, 7, 8, 9], "quotient_max": 10},
                ),
            ],
        ),
    ]
    for order, slug, name, operation, monsters in stages:
        stage, _ = Stage.objects.using(alias).get_or_create(
            order=order, defaults={"slug": slug, "name": name, "operation": operation}
        )
        for monster_order, (monster_name, emoji, hp, attack, xp, coins, params) in enumerate(
            monsters, 1
        ):
            Monster.objects.using(alias).get_or_create(
                stage=stage,
                order=monster_order,
                defaults={
                    "name": monster_name,
                    "emoji": emoji,
                    "max_hp": hp,
                    "attack": attack,
                    "xp_reward": xp,
                    "coin_reward": coins,
                    "question_params": params,
                    "is_boss": monster_order == 4,
                },
            )


class Migration(migrations.Migration):
    dependencies = [("game", "0002_stage_one_content")]
    operations = [migrations.RunPython(seed_later_stages, migrations.RunPython.noop)]
