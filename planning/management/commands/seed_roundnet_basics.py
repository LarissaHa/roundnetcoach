from django.core.management.base import BaseCommand

from planning.models import TeamGroup


class Command(BaseCommand):
    help = 'Legt die Standard-Gruppen für die Roundnet-App an.'

    def handle(self, *args, **options):
        for group_name in ['Alle', 'Leistungstraining']:
            TeamGroup.objects.get_or_create(name=group_name)
        self.stdout.write(self.style.SUCCESS('Standard-Gruppen wurden angelegt.'))
