from django.core.management.base import BaseCommand

from matchmaking.ml.simulador import generar_mundo


class Command(BaseCommand):
    help = 'Genera datos sinteticos: catalogo, mentores, aprendices y valoraciones.'

    def add_arguments(self, parser):
        parser.add_argument('--semilla', type=int, default=7)
        parser.add_argument('--mentores', type=int, default=36)
        parser.add_argument('--aprendices', type=int, default=100)

    def handle(self, *args, **opts):
        r = generar_mundo(
            semilla=opts['semilla'],
            n_mentores=opts['mentores'],
            n_aprendices=opts['aprendices'],
        )
        self.stdout.write(self.style.SUCCESS(
            f"Sembrados {r['mentores']} mentores, {r['aprendices']} aprendices "
            f"y {r['valoraciones']} valoraciones (todo sintético)."
        ))
