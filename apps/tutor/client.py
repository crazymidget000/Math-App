"""Server-only OpenRouter calls. Provider failures never reach the child."""

import json
import math

import httpx
from django.conf import settings

from .validate import HintRejected, validate_hint

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
SYSTEM_PROMPT = (
    "You are a kind wizard helping a 6-10 year old with math. Use short, simple sentences. "
    "Explain how to solve the question without stating the final answer, in digits or in "
    "words. Encourage the child. "
    "For add, try counting_on or make_ten. For sub, try count_back. "
    "For mul, try skip_count or arrays (equal groups). "
    "For div, try fact_family (think of the matching times fact) or sharing into equal groups. "
    "Return only a JSON object with encouragement (a nonempty string, at most 160 characters), "
    "steps (1-4 nonempty strings, each at most 160 characters), and strategy "
    "(counting_on, make_ten, count_back, skip_count, arrays, fact_family, or other)."
)
# Server-owned symbols; the stored question prompt is never sent to the provider.
SYMBOLS = {"add": "+", "sub": "-", "mul": "×", "div": "÷"}

# Canned hints contain no digits, so they can never leak an answer.
FALLBACK_HINTS = {
    "add": (["Start with the first number. Count on by the second number."], "counting_on"),
    "sub": (["Start with the first number. Count back by the second number."], "count_back"),
    "mul": (
        [
            "Make equal groups: the first number tells how many groups.",
            "Skip count by the group size to find the total.",
        ],
        "skip_count",
    ),
    "div": (
        [
            "Think of a times fact: what times the second number makes the first?",
            "Or share the first number into equal groups and count one group.",
        ],
        "fact_family",
    ),
}


def fallback_hint(operation):
    steps, strategy = FALLBACK_HINTS.get(
        operation, (["Try drawing the numbers to help you think."], "other")
    )
    return {
        "encouragement": "Good try! Let's work through it.",
        "steps": list(steps),
        "strategy": strategy,
    }


def build_prompt_payload(question):
    """Only server-generated numbers and a whitelisted operation; nothing the child typed."""
    if question.operation not in SYMBOLS:
        raise ValueError("Unsupported operation")
    a, b = int(question.operand_a), int(question.operand_b)
    return {
        "question": f"{a} {SYMBOLS[question.operation]} {b}",
        "a": a,
        "b": b,
        "operation": question.operation,
    }


def request_hint(question):
    """Return (validated hint, status, reason). `reason` is a safe code, empty when ok."""
    fallback = fallback_hint(question.operation)
    if not settings.OPENROUTER_API_KEY or not settings.OPENROUTER_MODEL:
        return fallback, "fallback", "not_configured"
    try:
        timeout = float(settings.AI_TIMEOUT_SECONDS)
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Invalid timeout")
        payload = build_prompt_payload(question)
    except (ValueError, TypeError):
        return fallback, "fallback", "bad_config"
    try:
        response = httpx.post(
            OPENROUTER_URL,
            headers={"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}"},
            json={
                "model": settings.OPENROUTER_MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
                "response_format": {"type": "json_object"},
                "max_tokens": 300,
            },
            timeout=timeout,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return validate_hint(content, answer=question.correct_answer), "ok", ""
    # Do not log provider responses or exception strings: they can contain secrets.
    except httpx.TimeoutException:
        return fallback, "fallback", "timeout"
    except httpx.HTTPError:
        return fallback, "fallback", "http_error"
    except HintRejected as rejected:
        return fallback, "fallback", rejected.reason
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        return fallback, "fallback", "bad_response"
