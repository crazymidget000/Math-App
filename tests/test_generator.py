"""Stage 1–4 fixtures mirror docs/plan.md, section 6; no database needed."""

import random
import unittest
from copy import deepcopy

from apps.game.generator import generate_question

PARAMETER_SETS = {
    "stage1_slime": {"op": "add", "max_sum": 10},
    "stage1_goblin": {"op": "add", "max_sum": 20},
    "stage1_troll": {"op": "add", "a_range": [10, 99], "b_range": [1, 9]},
    "stage1_boss": {"op": "add", "a_range": [10, 99], "b_range": [10, 99], "max_sum": 100},
    "stage2_monster1": {"op": "sub", "max_a": 10},
    "stage2_monster2": {"op": "sub", "max_a": 20},
    "stage2_monster3": {"op": "sub", "a_range": [20, 99], "b_range": [1, 9]},
    "stage2_boss": {"op": "sub", "a_range": [20, 100], "b_range": [10, 99]},
    "stage3_monster1": {"op": "mul", "factors": [2, 5, 10], "other_max": 10},
    "stage3_monster2": {"op": "mul", "factors": [3, 4, 6], "other_max": 10},
    "stage3_monster3": {"op": "mul", "factors": [7, 8, 9], "other_max": 10},
    "stage3_boss": {"op": "mul", "a_range": [2, 10], "b_range": [2, 10]},
    "stage4_monster1": {"op": "div", "divisors": [2, 5, 10], "quotient_max": 10},
    "stage4_monster2": {"op": "div", "divisors": [3, 4, 6], "quotient_max": 10},
    "stage4_monster3": {"op": "div", "divisors": [7, 8, 9], "quotient_max": 10},
    "stage4_boss": {"op": "div", "divisors": [2, 3, 4, 5, 6, 7, 8, 9], "quotient_max": 10},
}


class GeneratorTests(unittest.TestCase):
    def test_every_monster_constraints_and_arithmetic(self):
        for name, params in PARAMETER_SETS.items():
            with self.subTest(monster=name):
                original = deepcopy(params)
                rng = random.Random(42)
                questions = [generate_question(params, rng) for _ in range(1000)]
                self.assertGreater(len(set(questions)), 1)
                for q in questions:
                    self.assertEqual(q.operation, params["op"])
                    for value in (q.a, q.b, q.answer):
                        self.assertIs(type(value), int)
                        self.assertGreaterEqual(value, 0)
                    for key, value in (("a_range", q.a), ("b_range", q.b)):
                        if key in params:
                            self.assertLessEqual(params[key][0], value)
                            self.assertLessEqual(value, params[key][1])
                    if q.operation == "add":
                        self.assertEqual(q.answer, q.a + q.b)
                        self.assertEqual(q.prompt, f"{q.a} + {q.b}")
                        if "max_sum" in params:
                            self.assertLessEqual(q.answer, params["max_sum"])
                    elif q.operation == "sub":
                        self.assertEqual(q.answer, q.a - q.b)
                        self.assertEqual(q.prompt, f"{q.a} - {q.b}")
                        self.assertGreaterEqual(q.a, q.b)
                        if "max_a" in params:
                            self.assertLessEqual(q.a, params["max_a"])
                    elif q.operation == "mul":
                        self.assertEqual(q.answer, q.a * q.b)
                        self.assertEqual(q.prompt, f"{q.a} × {q.b}")
                        if "factors" in params:
                            self.assertIn(q.a, params["factors"])
                            self.assertLessEqual(q.b, params["other_max"])
                    elif q.operation == "div":
                        self.assertIn(q.b, params["divisors"])
                        self.assertGreater(q.b, 0)
                        self.assertLessEqual(q.answer, params["quotient_max"])
                        self.assertEqual(q.a, q.answer * q.b)
                        self.assertEqual(q.prompt, f"{q.a} ÷ {q.b}")
                    else:
                        self.fail(f"unexpected operation {q.operation}")
                if params["op"] == "mul" and "factors" in params:
                    self.assertEqual({q.a for q in questions}, set(params["factors"]))
                if params["op"] == "div":
                    self.assertEqual({q.b for q in questions}, set(params["divisors"]))
                    self.assertIn(0, {q.answer for q in questions})
                self.assertEqual(params, original)

    def test_seed_reproduces_each_monster_sequence(self):
        for name, params in PARAMETER_SETS.items():
            with self.subTest(monster=name):
                first, second = random.Random(123), random.Random(123)
                global_state = random.getstate()
                self.assertEqual(
                    [generate_question(params, first) for _ in range(50)],
                    [generate_question(params, second) for _ in range(50)],
                )
                self.assertEqual(random.getstate(), global_state)

    def test_inclusive_bounds_zero_and_single_possible_pair(self):
        cases = [
            ({"op": "add", "max_sum": 0}, (0, 0, 0)),
            ({"op": "sub", "max_a": 0}, (0, 0, 0)),
            (
                {"op": "add", "a_range": [90, 99], "b_range": [10, 99], "max_sum": 100},
                (90, 10, 100),
            ),
            ({"op": "sub", "a_range": [20, 30], "b_range": [30, 99]}, (30, 30, 0)),
            ({"op": "add", "a_range": [99, 99], "b_range": [9, 9]}, (99, 9, 108)),
            ({"op": "sub", "a_range": [100, 100], "b_range": [10, 10]}, (100, 10, 90)),
            ({"op": "mul", "factors": [7], "other_max": 0}, (7, 0, 0)),
            ({"op": "mul", "a_range": [2, 2], "b_range": [10, 10]}, (2, 10, 20)),
            ({"op": "div", "divisors": [5], "quotient_max": 0}, (0, 5, 0)),
        ]
        for params, expected in cases:
            with self.subTest(params=params):
                q = generate_question(params, random.Random(42))
                self.assertEqual((q.a, q.b, q.answer), expected)

    def test_invalid_or_impossible_parameters(self):
        cases = [
            {},
            {"op": "mul"},
            {"op": "add"},
            {"op": "sub"},
            {"op": "add", "max_sum": -1},
            {"op": "sub", "max_a": True},
            {"op": "add", "max_sum": 1.5},
            {"op": "add", "a_range": [9, 2], "b_range": [1, 9]},
            {"op": "add", "a_range": [-1, 2], "b_range": [1, 9]},
            {"op": "add", "a_range": [1], "b_range": [1, 9]},
            {"op": "add", "a_range": None, "max_sum": 10},
            {"op": "add", "a_range": [True, 2], "max_sum": 10},
            {"op": "add", "a_range": [10, 20], "b_range": [10, 20], "max_sum": 19},
            {"op": "sub", "a_range": [1, 2], "b_range": [3, 4]},
            {"op": "sub", "a_range": [20, 30], "b_range": [1, 9], "max_a": 10},
            {"op": "div"},
            {"op": "mul", "factors": [], "other_max": 10},
            {"op": "mul", "factors": [2], "other_max": -1},
            {"op": "mul", "factors": [True], "other_max": 10},
            {"op": "mul", "factors": [2], "other_max": 1.5},
            {"op": "mul", "factors": [-2], "other_max": 10},
            {"op": "mul", "other_max": 10},
            {"op": "mul", "a_range": [2, 10]},
            {"op": "mul", "a_range": [10, 2], "b_range": [2, 10]},
            {"op": "mul", "factors": [2], "other_max": 10, "a_range": [2, 10], "b_range": [2, 10]},
            {"op": "div", "divisors": [0, 2], "quotient_max": 10},
            {"op": "div", "divisors": [], "quotient_max": 10},
            {"op": "div", "divisors": [2], "quotient_max": -1},
            {"op": "div", "divisors": [2], "quotient_max": True},
            {"op": "div", "divisors": [1.5], "quotient_max": 10},
            {"op": "div", "quotient_max": 10},
        ]
        for params in cases:
            with self.subTest(params=params), self.assertRaises(ValueError):
                generate_question(params, random.Random(42))
