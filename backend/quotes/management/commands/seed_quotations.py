from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from quotes.importer import import_quotations_csv
from quotes.models import PastQuotation, QuotationItem

SAMPLE = Path(__file__).resolve().parents[2] / "sample_data" / "sample_quotations.csv"


class Command(BaseCommand):
    help = "Load the sample past quotations (with BOQ lines) into the database."

    def add_arguments(self, parser):
        parser.add_argument("--replace", action="store_true",
                            help="Delete all existing past quotations first.")
        parser.add_argument("--if-needed", action="store_true",
                            help="Load only when no real BOQ items (with names) exist yet.")

    def handle(self, *args, **options):
        if options["if_needed"] and QuotationItem.objects.exclude(item="").exists():
            self.stdout.write("Real quotations already present - skipping sample data.")
            return
        if options["replace"]:
            PastQuotation.objects.all().delete()
        if not SAMPLE.exists():
            raise CommandError(f"Sample file not found: {SAMPLE}")
        with SAMPLE.open("rb") as fh:
            result = import_quotations_csv(fh)
        self.stdout.write(self.style.SUCCESS(
            f"Created {result['created']}, updated {result['updated']} quotations."))
        for problem in result["problems"]:
            self.stdout.write(self.style.WARNING(problem))
