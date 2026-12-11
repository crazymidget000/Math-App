"""Look up optional CC0 art for monsters and heroes.

Each tag returns the image URL, or "" when there is no file. Templates show
the emoji whenever the URL is empty, so a missing image never breaks a page.
"""

from django import template
from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import staticfiles_storage
from django.templatetags.static import static
from django.utils.text import slugify

register = template.Library()


def _art_url(path):
    try:
        if staticfiles_storage.exists(path) or finders.find(path):
            return static(path)
    except ValueError:
        pass
    return ""


@register.simple_tag
def monster_art(monster):
    """URL for static/img/monsters/<monster-name>.png, or ""."""
    return _art_url(f"img/monsters/{slugify(monster.name)}.png")


@register.simple_tag
def hero_art(hero):
    """URL for static/img/heroes/<prince|princess>.png, or ""."""
    return _art_url(f"img/heroes/{slugify(hero)}.png")
