from django.core.management.base import BaseCommand, CommandError

from matchmaking.ml.entrenamiento import SEMILLA_POR_DEFECTO, DatosInsuficientes, entrenar


class Command(BaseCommand):
    help = 'Entrena el modelo con las valoraciones y guarda una nueva version activa.'

    def add_arguments(self, parser):
        parser.add_argument('--semilla', type=int, default=SEMILLA_POR_DEFECTO)

    def handle(self, *args, **opts):
        try:
            version = entrenar(opts['semilla'])
        except DatosInsuficientes as exc:
            raise CommandError(str(exc)) from exc
        m = version.metricas
        self.stdout.write(self.style.SUCCESS(
            f'Version {version.id} activa con {version.n_muestras} muestras.'
        ))
        for nombre in ('modelo', 'baseline_cobertura', 'baseline_aleatorio'):
            self.stdout.write(f'  {nombre:20s} {m[nombre]}')
