from django.db import models

# Icon and label shown next to a hint for each validated `strategy` (plan §8).
STRATEGY_DISPLAY = {
    "counting_on": ("👉", "Count on"),
    "make_ten": ("🔟", "Make ten"),
    "count_back": ("👈", "Count back"),
    "skip_count": ("🦘", "Skip count"),
    "arrays": ("🟦", "Equal groups"),
    "fact_family": ("👪", "Fact family"),
    "other": ("✨", "Wizard tip"),
}


class HintRequest(models.Model):
    class Status(models.TextChoices):
        OK = "ok", "OK"
        FALLBACK = "fallback", "Fallback"
        LIMIT_REACHED = "limit_reached", "Limit reached"
        ERROR = "error", "Error"

    question = models.OneToOneField(
        "game.Question", on_delete=models.CASCADE, related_name="wizard_hint"
    )
    response_json = models.JSONField()
    status = models.CharField(max_length=16, choices=Status.choices)
    # Short, safe code explaining a fallback (e.g. "answer_leaked", "timeout"); never raw output.
    reason = models.CharField(max_length=32, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"Wizard hint for question {self.question_id}"

    @property
    def is_resting(self):
        return self.status == self.Status.LIMIT_REACHED

    @property
    def strategy_key(self):
        """The stored strategy if it's a known one, else "other" (safe icon fallback)."""
        strategy = (self.response_json or {}).get("strategy")
        return strategy if strategy in STRATEGY_DISPLAY else "other"

    @property
    def strategy_display(self):
        return STRATEGY_DISPLAY[self.strategy_key]

    @property
    def strategy_icon(self):
        return self.strategy_display[0]

    @property
    def strategy_label(self):
        return self.strategy_display[1]
