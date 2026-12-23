from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from mne.monitoring.strategic_plan_import import import_strategic_plan


class Command(BaseCommand):
    help = "Import strategic objectives, outputs, indicators, and annual targets from a MEAL framework DOCX."

    def add_arguments(self, parser):
        parser.add_argument("docx", nargs="?", default="static/RICE West Nile 2025 to 2029 Strategic Plan MEAL Framework.docx")
        parser.add_argument("--dry-run", action="store_true", help="Validate and report without saving changes.")

    def handle(self, *args, **options):
        path = Path(options["docx"])
        if not path.exists():
            raise CommandError(f"DOCX not found: {path}")
        try:
            stats = import_strategic_plan(path, dry_run=options["dry_run"])
        except Exception as exc:
            raise CommandError(str(exc)) from exc
        label = "Validated" if options["dry_run"] else "Imported"
        details = ", ".join(f"{key}={value}" for key, value in stats.items())
        self.stdout.write(self.style.SUCCESS(f"{label}: {details}"))
