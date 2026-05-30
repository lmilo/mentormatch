from django.db import models


class Preference(models.Model):
    """Preferencia de un catálogo categorizado (ej. Música: Rock).

    Permite que una persona tenga varias preferencias por categoría, en lugar
    de un único valor por campo como en el modelo original del ejercicio.
    """

    class Category(models.TextChoices):
        MUSICA = 'musica', 'Música'
        DEPORTE = 'deporte', 'Deporte'
        HOBBY = 'hobby', 'Hobby'
        MASCOTA = 'mascota', 'Mascota'
        INTERES = 'interes', 'Interés'
        PERSONALIDAD = 'personalidad', 'Personalidad'

    categoria = models.CharField(max_length=20, choices=Category.choices)
    nombre = models.CharField(max_length=80)

    class Meta:
        unique_together = ('categoria', 'nombre')
        ordering = ['categoria', 'nombre']

    def __str__(self):
        return f'{self.get_categoria_display()}: {self.nombre}'


class Person(models.Model):
    nombre = models.CharField(max_length=120)
    edad = models.PositiveIntegerField()
    preferencias = models.ManyToManyField(
        Preference,
        related_name='personas',
        blank=True,
    )

    def __str__(self):
        return self.nombre

    def preferencias_por_categoria(self, categoria):
        """Devuelve el conjunto de nombres de preferencias de una categoría."""
        return set(
            self.preferencias.filter(categoria=categoria)
            .values_list('nombre', flat=True)
        )


class MatchTraining(models.Model):
    """Fila del dataset de entrenamiento (un par de personas).

    A diferencia del ejercicio base, las features de afinidad ya no son binarias
    (0/1 por igualdad exacta) sino similitudes de Jaccard continuas en [0, 1],
    lo que aporta mucha más señal al modelo.
    """

    edad_diff = models.IntegerField()
    sim_musica = models.FloatField()
    sim_deporte = models.FloatField()
    sim_hobby = models.FloatField()
    sim_mascota = models.FloatField()
    sim_interes = models.FloatField()
    sim_personalidad = models.FloatField()
    match = models.IntegerField()

    def __str__(self):
        return f'MatchTraining #{self.pk} (match={self.match})'
