from django.core.management.base import BaseCommand
from django.db import transaction

from matchmaking.models import Person, Preference

# Catálogo de preferencias por categoría.
CATALOGO = {
    Preference.Category.MUSICA: ['Rock', 'Pop', 'Jazz', 'Salsa', 'Electronica', 'Clasica'],
    Preference.Category.DEPORTE: ['Futbol', 'Tenis', 'Natacion', 'Ciclismo', 'Yoga'],
    Preference.Category.HOBBY: ['Lectura', 'Videojuegos', 'Cocina', 'Fotografia', 'Senderismo'],
    Preference.Category.MASCOTA: ['Perro', 'Gato', 'Ninguna'],
    Preference.Category.INTERES: ['Tecnologia', 'Arte', 'Viajes', 'Ciencia', 'Cine'],
    Preference.Category.PERSONALIDAD: ['Extrovertido', 'Introvertido', 'Creativo', 'Analitico'],
}

# Personas de ejemplo: (nombre, edad, {categoria: [preferencias]}).
# Diseñadas para producir tanto matches como no-matches.
PERSONAS = [
    ('Ana', 24, {'musica': ['Rock', 'Pop'], 'deporte': ['Futbol', 'Yoga'],
                 'hobby': ['Lectura', 'Fotografia'], 'mascota': ['Perro'],
                 'interes': ['Tecnologia', 'Viajes'], 'personalidad': ['Extrovertido', 'Creativo']}),
    ('Bruno', 26, {'musica': ['Rock', 'Jazz'], 'deporte': ['Futbol', 'Ciclismo'],
                   'hobby': ['Lectura', 'Senderismo'], 'mascota': ['Perro'],
                   'interes': ['Tecnologia', 'Ciencia'], 'personalidad': ['Extrovertido', 'Analitico']}),
    ('Carla', 23, {'musica': ['Pop', 'Electronica'], 'deporte': ['Yoga', 'Natacion'],
                   'hobby': ['Fotografia', 'Cocina'], 'mascota': ['Gato'],
                   'interes': ['Arte', 'Viajes'], 'personalidad': ['Creativo', 'Introvertido']}),
    ('Diego', 41, {'musica': ['Clasica', 'Jazz'], 'deporte': ['Tenis'],
                   'hobby': ['Lectura'], 'mascota': ['Ninguna'],
                   'interes': ['Ciencia', 'Cine'], 'personalidad': ['Analitico', 'Introvertido']}),
    ('Elena', 25, {'musica': ['Rock', 'Pop'], 'deporte': ['Futbol', 'Yoga'],
                   'hobby': ['Lectura', 'Fotografia'], 'mascota': ['Perro'],
                   'interes': ['Tecnologia', 'Viajes'], 'personalidad': ['Extrovertido', 'Creativo']}),
    ('Felipe', 30, {'musica': ['Electronica'], 'deporte': ['Ciclismo', 'Natacion'],
                    'hobby': ['Videojuegos'], 'mascota': ['Gato'],
                    'interes': ['Tecnologia'], 'personalidad': ['Introvertido']}),
    ('Gabriela', 28, {'musica': ['Salsa', 'Pop'], 'deporte': ['Yoga'],
                      'hobby': ['Cocina', 'Senderismo'], 'mascota': ['Perro', 'Gato'],
                      'interes': ['Viajes', 'Arte'], 'personalidad': ['Extrovertido']}),
    ('Hugo', 22, {'musica': ['Rock', 'Jazz'], 'deporte': ['Futbol'],
                  'hobby': ['Lectura', 'Senderismo'], 'mascota': ['Perro'],
                  'interes': ['Ciencia', 'Tecnologia'], 'personalidad': ['Analitico', 'Extrovertido']}),
    ('Ines', 35, {'musica': ['Clasica'], 'deporte': ['Tenis', 'Natacion'],
                  'hobby': ['Lectura', 'Cocina'], 'mascota': ['Ninguna'],
                  'interes': ['Arte', 'Cine'], 'personalidad': ['Introvertido', 'Creativo']}),
    ('Julian', 27, {'musica': ['Pop', 'Electronica'], 'deporte': ['Yoga', 'Ciclismo'],
                    'hobby': ['Fotografia', 'Videojuegos'], 'mascota': ['Gato'],
                    'interes': ['Tecnologia', 'Arte'], 'personalidad': ['Creativo']}),
    ('Karen', 24, {'musica': ['Rock', 'Pop'], 'deporte': ['Futbol', 'Yoga'],
                   'hobby': ['Fotografia'], 'mascota': ['Perro'],
                   'interes': ['Viajes', 'Tecnologia'], 'personalidad': ['Extrovertido', 'Creativo']}),
    ('Leo', 45, {'musica': ['Jazz', 'Clasica'], 'deporte': ['Tenis'],
                 'hobby': ['Lectura'], 'mascota': ['Ninguna'],
                 'interes': ['Ciencia'], 'personalidad': ['Analitico']}),
    ('Marta', 29, {'musica': ['Salsa'], 'deporte': ['Natacion', 'Ciclismo'],
                   'hobby': ['Cocina', 'Senderismo'], 'mascota': ['Perro'],
                   'interes': ['Viajes', 'Cine'], 'personalidad': ['Extrovertido']}),
    ('Nicolas', 26, {'musica': ['Rock', 'Jazz'], 'deporte': ['Futbol', 'Ciclismo'],
                     'hobby': ['Lectura', 'Senderismo'], 'mascota': ['Perro'],
                     'interes': ['Tecnologia', 'Ciencia'], 'personalidad': ['Extrovertido', 'Analitico']}),
]


class Command(BaseCommand):
    help = 'Crea el catálogo de preferencias y un conjunto de personas de ejemplo.'

    @transaction.atomic
    def handle(self, *args, **options):
        Person.objects.all().delete()
        Preference.objects.all().delete()

        # Catálogo de preferencias indexado por (categoria, nombre).
        catalogo = {}
        for categoria, nombres in CATALOGO.items():
            for nombre in nombres:
                pref = Preference.objects.create(categoria=categoria, nombre=nombre)
                catalogo[(categoria, nombre)] = pref

        for nombre, edad, prefs in PERSONAS:
            persona = Person.objects.create(nombre=nombre, edad=edad)
            ids = [
                catalogo[(categoria, valor)].id
                for categoria, valores in prefs.items()
                for valor in valores
            ]
            persona.preferencias.set(ids)

        self.stdout.write(self.style.SUCCESS(
            f'Sembrados: {Preference.objects.count()} preferencias y '
            f'{Person.objects.count()} personas.'
        ))
