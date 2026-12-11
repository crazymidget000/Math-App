"""Stage 2–5 rows created by the seed command when they are missing.

Migration 0003 keeps its own copy of this data so later edits here do not
rewrite applied history. This module must stay free of model imports.
"""

# Same HP, attack, XP, and coin pattern as Stage 1. Section 7 sets HP and attack.
_REWARDS = (
    (60, 15, 40, 10),
    (80, 15, 50, 15),
    (100, 15, 60, 20),
    (140, 20, 100, 40),
)


def _monsters(rows):
    monsters = []
    for order, (name, emoji, params) in enumerate(rows, 1):
        max_hp, attack, xp_reward, coin_reward = _REWARDS[order - 1]
        monsters.append(
            {
                "order": order,
                "name": name,
                "emoji": emoji,
                "max_hp": max_hp,
                "attack": attack,
                "xp_reward": xp_reward,
                "coin_reward": coin_reward,
                "is_boss": order == 4,
                "question_params": params,
            }
        )
    return monsters


LATER_STAGES = [
    {
        "order": 2,
        "slug": "subtraction-swamp",
        "name": "Subtraction Swamp",
        "operation": "sub",
        "monsters": _monsters(
            [
                ("Frog", "🐸", {"op": "sub", "max_a": 10}),
                ("Snake", "🐍", {"op": "sub", "max_a": 20}),
                ("Crocodile", "🐊", {"op": "sub", "a_range": [20, 99], "b_range": [1, 9]}),
                ("Swamp Dragon", "🐲", {"op": "sub", "a_range": [20, 100], "b_range": [10, 99]}),
            ]
        ),
    },
    {
        "order": 3,
        "slug": "multiplication-mountain",
        "name": "Multiplication Mountain",
        "operation": "mul",
        "monsters": _monsters(
            [
                ("Hawk", "🦅", {"op": "mul", "factors": [2, 5, 10], "other_max": 10}),
                ("Goat", "🐐", {"op": "mul", "factors": [3, 4, 6], "other_max": 10}),
                ("Bear", "🐻", {"op": "mul", "factors": [7, 8, 9], "other_max": 10}),
                ("Yeti", "🧊", {"op": "mul", "a_range": [2, 10], "b_range": [2, 10]}),
            ]
        ),
    },
    {
        "order": 4,
        "slug": "division-desert",
        "name": "Division Desert",
        "operation": "div",
        "monsters": _monsters(
            [
                ("Beetle", "🪲", {"op": "div", "divisors": [2, 5, 10], "quotient_max": 10}),
                ("Camel", "🐫", {"op": "div", "divisors": [3, 4, 6], "quotient_max": 10}),
                ("Scorpion", "🦂", {"op": "div", "divisors": [7, 8, 9], "quotient_max": 10}),
                (
                    "Sphinx",
                    "🦁",
                    {"op": "div", "divisors": [2, 3, 4, 5, 6, 7, 8, 9], "quotient_max": 10},
                ),
            ]
        ),
    },
    {
        "order": 5,
        "slug": "mixed-castle",
        "name": "Mixed Castle",
        "operation": "mixed",
        "monsters": _monsters(
            [
                (
                    "Sprite",
                    "🧚",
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
                    {
                        "op": "mixed",
                        "pool": [
                            {
                                "op": "add",
                                "a_range": [10, 99],
                                "b_range": [10, 99],
                                "max_sum": 100,
                            },
                            {"op": "sub", "a_range": [20, 100], "b_range": [10, 99]},
                            {"op": "mul", "a_range": [2, 10], "b_range": [2, 10]},
                            {
                                "op": "div",
                                "divisors": [2, 3, 4, 5, 6, 7, 8, 9],
                                "quotient_max": 10,
                            },
                        ],
                    },
                ),
            ]
        ),
    },
]


def ensure_later_stages(stage_model, monster_model, using=None):
    """Create any missing Stage 2–5 rows. Existing rows and player progress stay put."""
    stages = stage_model.objects.using(using) if using is not None else stage_model.objects
    monsters = monster_model.objects.using(using) if using is not None else monster_model.objects
    for spec in LATER_STAGES:
        stage, _ = stages.get_or_create(
            order=spec["order"],
            defaults={
                "slug": spec["slug"],
                "name": spec["name"],
                "operation": spec["operation"],
            },
        )
        for monster in spec["monsters"]:
            monsters.get_or_create(
                stage=stage,
                order=monster["order"],
                defaults={key: value for key, value in monster.items() if key != "order"},
            )
