from django.core.management.base import BaseCommand, CommandError

from credentials.models import Institution
from credentials.services.issuer_proof import bootstrap_demo_key
from credentials.services.registry import RegistryRejected, RegistryUnavailable


class Command(BaseCommand):
    help = "Anchor a fictional issuer's demo public key in the live Compellio Registry."

    def add_arguments(self, parser):
        parser.add_argument("--institution", default="Kosovo Engineering Institute")

    def handle(self, *args, **options):
        institution = Institution.objects.filter(name=options["institution"], trust_status="self_asserted").first()
        if not institution:
            raise CommandError("The self-asserted demonstration institution was not found. Run seed_demo first.")
        try:
            key = bootstrap_demo_key(institution)
        except (RegistryRejected, RegistryUnavailable, ValueError, OSError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Demo public key anchored: {key.tar_id} ({key.fingerprint})"))
