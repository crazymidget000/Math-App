from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from apps.game.rules import xp_to_next_level
from apps.game.services import stage_accuracy

from .forms import SignupForm


def home(request):
    return render(request, "home.html")


def signup(request):
    if request.user.is_authenticated:
        return redirect("play")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("play")
    return render(request, "accounts/signup.html", {"form": form})


@require_http_methods(["GET", "HEAD"])
@login_required
def profile(request):
    player = getattr(request.user, "player", None)
    return render(
        request,
        "accounts/profile.html",
        {
            "player": player,
            "xp_threshold": xp_to_next_level(player.level) if player is not None else None,
            "accuracy_rows": stage_accuracy(player) if player is not None else [],
        },
    )
