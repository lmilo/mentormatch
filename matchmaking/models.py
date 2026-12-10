from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# Franjas semanales: dia-franja. 5 dias x 3 franjas = 15 posibles horarios.
DIAS = ['lun', 'mar', 'mie', 'jue', 'vie']
FRANJAS = ['man', 'tar', 'noc']
HORARIOS = [f'{d}-{f}' for d in DIAS for f in FRANJAS]
IDIOMAS = ['es', 'en', 'pt']
ESTILOS = ['practico', 'teorico', 'estructurado', 'informal']


class Skill(models.Model):
    """Habilidad del catalogo. El mentor la ofrece; el aprendiz la busca."""

    class Area(models.TextChoices):
        BACKEND = 'backend', 'Backend'
        FRONTEND = 'frontend', 'Frontend'
        DATOS = 'datos', 'Datos e IA'
        DEVOPS = 'devops', 'DevOps'
        CARRERA = 'carrera', 'Carrera'

    area = models.CharField(max_length=20, choices=Area.choices)
    nombre = models.CharField(max_length=80)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['area', 'nombre'], name='skill_unica_por_area'),
        ]
        ordering = ['area', 'nombre']

    def __str__(self):
        return self.nombre


class Perfil(models.Model):
    """Campos comunes de mentores y aprendices."""

    nombre = models.CharField(max_length=120)
    anios_experiencia = models.PositiveSmallIntegerField(
        validators=[MaxValueValidator(50)],
    )
    horarios = models.JSONField(default=list, blank=True)
    idiomas = models.JSONField(default=list, blank=True)
    estilos = models.JSONField(default=list, blank=True)

    class Meta:
        abstract = True
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Mentor(Perfil):
    habilidades = models.ManyToManyField(Skill, related_name='mentores', blank=True)
    cupo = models.PositiveSmallIntegerField(
        default=2, validators=[MinValueValidator(1), MaxValueValidator(10)],
    )


class Aprendiz(Perfil):
    habilidades_buscadas = models.ManyToManyField(Skill, related_name='aprendices', blank=True)
    objetivo = models.CharField(max_length=200, blank=True)

    class Meta(Perfil.Meta):
        verbose_name_plural = 'aprendices'


class Asignacion(models.Model):
    """Mentor asignado a un aprendiz. Un aprendiz tiene como maximo un mentor."""

    aprendiz = models.OneToOneField(Aprendiz, on_delete=models.CASCADE, related_name='asignacion')
    mentor = models.ForeignKey(Mentor, on_delete=models.CASCADE, related_name='asignaciones')
    probabilidad = models.FloatField()
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'asignaciones'


class Valoracion(models.Model):
    """Feedback de una sesion: es la etiqueta de entrenamiento del modelo.

    Guarda las features como estaban al momento de la sesion, para que el
    reentrenamiento no dependa del estado actual de los perfiles.
    """

    aprendiz = models.ForeignKey(Aprendiz, on_delete=models.CASCADE, related_name='valoraciones')
    mentor = models.ForeignKey(Mentor, on_delete=models.CASCADE, related_name='valoraciones')
    features = models.JSONField()
    puntaje = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'valoraciones'

    @property
    def exito(self) -> int:
        return int(self.puntaje >= 4)


class ModelVersion(models.Model):
    """Modelo entrenado. El binario vive en la base porque el disco de Render
    es efimero: asi sobrevive a los despliegues y queda historial."""

    creada = models.DateTimeField(auto_now_add=True)
    artefacto = models.BinaryField()
    metricas = models.JSONField()
    coeficientes = models.JSONField()
    n_muestras = models.PositiveIntegerField()
    semilla = models.PositiveIntegerField()
    activo = models.BooleanField(default=False)

    class Meta:
        ordering = ['-creada']
