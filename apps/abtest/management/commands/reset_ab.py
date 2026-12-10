from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.abtest.models import ABVisitor


class Command(BaseCommand):
    help = "Delete all A/B visitor rows so stats start at zero. Refuses without --yes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Confirm deletion of every A/B visitor row.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["yes"]:
            raise CommandError("Refusing to reset A/B data without --yes.")

        deleted, _ = ABVisitor.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {deleted} A/B visitor row(s)."))
