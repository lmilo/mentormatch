from django.core.management.base import BaseCommand

from matchmaking.ml.dataset_generator import generar_dataset
from matchmaking.ml.train_model import entrenar_modelo


class Command(BaseCommand):
    help = 'Genera el dataset desde las personas registradas y entrena el modelo.'

    def handle(self, *args, **options):
        self.stdout.write('Generando dataset...')
        generar_dataset()
        self.stdout.write('Entrenando modelo...')
        entrenar_modelo()
        self.stdout.write(self.style.SUCCESS('Listo: modelo entrenado (model.pkl).'))
