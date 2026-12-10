from django.core.management.base import BaseCommand

from matchmaking.ml.entrenamiento import entrenar
from matchmaking.ml.simulador import generar_mundo
from matchmaking.models import Mentor, ModelVersion


class Command(BaseCommand):
    help = 'Arranque de la demo: siembra y entrena solo si la base esta vacia (idempotente).'

    def handle(self, *args, **opts):
        if not Mentor.objects.exists():
            generar_mundo()
            self.stdout.write('Datos sinteticos sembrados.')
        if not ModelVersion.objects.filter(activo=True).exists():
            entrenar()
            self.stdout.write('Modelo entrenado.')
