import logging

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from apps.game.models import Question

from . import client
from .models import HintRequest

logger = logging.getLogger(__name__)


def hints_used_today(user_id):
    """Hints that counted toward today's limit (resting messages do not count)."""
    start_of_day = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return (
        HintRequest.objects.filter(
            question__battle__player__user_id=user_id, created_at__gte=start_of_day
        )
        .exclude(status=HintRequest.Status.LIMIT_REACHED)
        .count()
    )


@transaction.atomic
def hint_for_question(question):
    # Lock only the answered question, not the battle or next question. Repeated clicks
    # share one result without blocking the player's next answer during the AI call.
    question = Question.objects.select_for_update().get(pk=question.pk)
    saved = HintRequest.objects.filter(question=question).first()
    if saved is not None:
        # One hint per question: no provider call and no new row, so it doesn't count again.
        return saved
    # Then lock the player's User row (never locked by battle code) so hint requests for
    # different questions are counted one at a time and can't overshoot the daily limit.
    user_id = (
        Question.objects.filter(pk=question.pk).values_list("battle__player__user_id", flat=True)
    ).get()
    User.objects.select_for_update().values_list("pk", flat=True).get(pk=user_id)
    if hints_used_today(user_id) >= settings.AI_DAILY_HINT_LIMIT:
        hint = client.fallback_hint(question.operation)
        status, reason = HintRequest.Status.LIMIT_REACHED, "limit_reached"
    else:
        hint, status, reason = client.request_hint(question)
    if status != HintRequest.Status.OK:
        logger.info("Wizard hint question=%s status=%s reason=%s", question.pk, status, reason)
    return HintRequest.objects.create(
        question=question, response_json=hint, status=status, reason=reason
    )
