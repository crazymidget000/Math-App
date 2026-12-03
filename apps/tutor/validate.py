"""Validate the small, structured hint used by the battle page."""

import json
import re

MAX_STEPS = 4
MAX_TEXT_LENGTH = 160
REQUIRED_KEYS = ("encouragement", "steps", "strategy")
STRATEGIES = frozenset(
    {"counting_on", "make_ten", "count_back", "skip_count", "arrays", "fact_family", "other"}
)

_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


class HintRejected(ValueError):
    """A provider hint that must not be shown. `reason` is a short, safe code to record."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _valid_text(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > MAX_TEXT_LENGTH
        or "\x00" in value
    ):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _number_words(number):
    """Spell 0-999 the way a hint might ("twelve", "twenty-one", "one hundred four")."""
    if number < 20:
        return _ONES[number]
    if number < 100:
        tens, ones = divmod(number, 10)
        return _TENS[tens] + (f"[- ]{_ONES[ones]}" if ones else "")
    hundreds, rest = divmod(number, 100)
    return f"{_ONES[hundreds]} hundred" + (f"(?: and)? {_number_words(rest)}" if rest else "")


def leaks_answer(text, answer):
    """True if `answer` appears as a standalone number (e.g. 12 but not 112), or spelled out."""
    answer = int(answer)
    if re.search(rf"(?<!\d){answer}(?!\d)", text):
        return True
    if 0 <= answer < 1000:
        words = _number_words(answer)
        return re.search(rf"(?<![\w-]){words}(?![\w-])", text, re.IGNORECASE) is not None
    return False


def validate_hint(content, answer=None):
    """Return only validated display fields, or raise HintRejected with a reason code."""
    if not isinstance(content, str):
        raise HintRejected("malformed_json")
    try:
        data = json.loads(content)
    except (ValueError, RecursionError) as error:
        raise HintRejected("malformed_json") from error
    if not isinstance(data, dict):
        raise HintRejected("malformed_json")
    if any(key not in data for key in REQUIRED_KEYS):
        raise HintRejected("missing_key")
    encouragement, steps, strategy = (data[key] for key in REQUIRED_KEYS)
    if (
        not _valid_text(encouragement)
        or not isinstance(steps, list)
        or not 1 <= len(steps) <= MAX_STEPS
        or any(not _valid_text(step) for step in steps)
    ):
        raise HintRejected("invalid_fields")
    if not isinstance(strategy, str) or strategy not in STRATEGIES:
        raise HintRejected("invalid_strategy")
    if answer is not None and any(leaks_answer(text, answer) for text in [encouragement, *steps]):
        raise HintRejected("answer_leaked")
    return {"encouragement": encouragement, "steps": steps, "strategy": strategy}
