"""Database-independent questions for Stages 1–5."""

from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class GeneratedQuestion:
    prompt: str
    a: int
    b: int
    operation: str
    answer: int


def _nonnegative_integer(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return value


def _integer_list(values, name, *, allow_zero):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f"{name} must be a non-empty list of integers")
    numbers = []
    for value in values:
        number = _nonnegative_integer(value, name)
        if number == 0 and not allow_zero:
            raise ValueError(f"{name} must not contain zero")
        numbers.append(number)
    return numbers


def _operand_range(params, name, default_max):
    if name not in params:
        if default_max is None:
            raise ValueError(f"{name} is required when no maximum is configured")
        return 0, default_max
    bounds = params[name]
    if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
        raise ValueError(f"{name} must contain two inclusive integer bounds")
    lower, upper = (_nonnegative_integer(value, name) for value in bounds)
    if lower > upper:
        raise ValueError(f"{name} lower bound must not exceed its upper bound")
    return lower, upper


def generate_question(params: dict, rng: Random) -> GeneratedQuestion:
    """Generate a question using the monster's JSON params and the supplied RNG.

    Supports ``add`` (inclusive ``max_sum``), ``sub`` (inclusive ``max_a``),
    ``mul`` (``factors`` with inclusive ``other_max``, or inclusive ranges),
    ``div`` (positive ``divisors`` and inclusive ``quotient_max``), and ``mixed``
    (a non-empty ``pool`` of those parameter sets; one entry is chosen and generated).
    Nested mixed entries are rejected. The returned operation is always the chosen
    concrete operation, never ``mixed``. Omitted add/sub
    ranges default to [0, maximum]; zero operands and zero answers are allowed.
    Explicit ranges and maximum constraints apply together. Subtraction always has
    a >= b. A factor multiplication uses the factor as the first operand and an
    integer from 0 through ``other_max`` as the second. Division chooses a positive
    divisor and a quotient from 0 through ``quotient_max``, then sets the dividend
    to quotient × divisor.

    Draw a feasible first operand, then a feasible second operand, without
    rejection loops. Invalid or impossible configurations raise ValueError.
    Reuse a seeded Random instance to reproduce an entire question sequence.
    This stateless function leaves battle-level repeat avoidance to the caller.
    """
    operation = params.get("op")
    if operation == "mixed":
        return _generate_mixed(params, rng)
    if operation == "mul":
        return _generate_multiplication(params, rng)
    if operation == "div":
        return _generate_division(params, rng)
    if operation not in ("add", "sub"):
        raise ValueError("op must be 'add', 'sub', 'mul', 'div', or 'mixed'")

    maximum_key = "max_sum" if operation == "add" else "max_a"
    maximum = (
        _nonnegative_integer(params[maximum_key], maximum_key) if maximum_key in params else None
    )
    a_min, a_max = _operand_range(params, "a_range", maximum)
    b_min, b_max = _operand_range(params, "b_range", maximum)

    if operation == "add":
        if maximum is not None:
            a_max = min(a_max, maximum - b_min)
    else:
        a_min = max(a_min, b_min)
        if maximum is not None:
            a_max = min(a_max, maximum)

    if a_min > a_max:
        raise ValueError("question parameters admit no valid operand pairs")

    a = rng.randint(a_min, a_max)
    if operation == "add":
        if maximum is not None:
            b_max = min(b_max, maximum - a)
        b = rng.randint(b_min, b_max)
        answer, symbol = a + b, "+"
    else:
        b = rng.randint(b_min, min(b_max, a))
        answer, symbol = a - b, "-"
    return GeneratedQuestion(
        prompt=f"{a} {symbol} {b}", a=a, b=b, operation=operation, answer=answer
    )


def _generate_mixed(params, rng):
    pool = params.get("pool")
    if not isinstance(pool, (list, tuple)) or not pool:
        raise ValueError("pool must be a non-empty list of question parameters")
    for entry in pool:
        if not isinstance(entry, dict):
            raise ValueError("pool entries must be question parameter dictionaries")
        if entry.get("op") == "mixed":
            raise ValueError("pool entries must not be mixed")
        # Validate every entry before drawing so a bad sibling cannot be skipped.
        generate_question(entry, Random(0))
    chosen = rng.choice(pool)
    return generate_question(chosen, rng)


def _generate_multiplication(params, rng):
    has_factors = "factors" in params
    has_ranges = "a_range" in params or "b_range" in params
    if has_factors and has_ranges:
        raise ValueError("multiplication accepts factors or operand ranges, not both")
    if has_factors:
        factors = _integer_list(params["factors"], "factors", allow_zero=True)
        if "other_max" not in params:
            raise ValueError("other_max is required with factors")
        other_max = _nonnegative_integer(params["other_max"], "other_max")
        a = rng.choice(factors)
        b = rng.randint(0, other_max)
    else:
        a_min, a_max = _operand_range(params, "a_range", None)
        b_min, b_max = _operand_range(params, "b_range", None)
        a = rng.randint(a_min, a_max)
        b = rng.randint(b_min, b_max)
    return GeneratedQuestion(prompt=f"{a} × {b}", a=a, b=b, operation="mul", answer=a * b)


def _generate_division(params, rng):
    if "divisors" not in params or "quotient_max" not in params:
        raise ValueError("division requires divisors and quotient_max")
    divisors = _integer_list(params["divisors"], "divisors", allow_zero=False)
    quotient_max = _nonnegative_integer(params["quotient_max"], "quotient_max")
    divisor = rng.choice(divisors)
    quotient = rng.randint(0, quotient_max)
    dividend = quotient * divisor
    return GeneratedQuestion(
        prompt=f"{dividend} ÷ {divisor}",
        a=dividend,
        b=divisor,
        operation="div",
        answer=quotient,
    )
