from django import forms

from .models import ESTILOS, HORARIOS, IDIOMAS, Aprendiz, Mentor, Skill

ETIQUETAS_DIA = {'lun': 'Lun', 'mar': 'Mar', 'mie': 'Mié', 'jue': 'Jue', 'vie': 'Vie'}
ETIQUETAS_FRANJA = {'man': 'Mañana', 'tar': 'Tarde', 'noc': 'Noche'}
ETIQUETAS_IDIOMA = {'es': 'Español', 'en': 'Inglés', 'pt': 'Portugués'}
ETIQUETAS_ESTILO = {'practico': 'Práctico', 'teorico': 'Teórico',
                    'estructurado': 'Estructurado', 'informal': 'Informal'}


def _opciones(valores, etiquetas=None):
    return [(v, (etiquetas or {}).get(v, v)) for v in valores]


class PerfilFormMixin(forms.Form):
    horarios = forms.MultipleChoiceField(
        choices=[(h, h) for h in HORARIOS], required=False, widget=forms.CheckboxSelectMultiple,
    )
    idiomas = forms.MultipleChoiceField(
        choices=_opciones(IDIOMAS, ETIQUETAS_IDIOMA), required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    estilos = forms.MultipleChoiceField(
        choices=_opciones(ESTILOS, ETIQUETAS_ESTILO), required=False,
        widget=forms.CheckboxSelectMultiple,
    )


class MentorForm(PerfilFormMixin, forms.ModelForm):
    habilidades = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(), widget=forms.CheckboxSelectMultiple,
        error_messages={'required': 'Elige al menos una habilidad.'},
    )

    class Meta:
        model = Mentor
        fields = ['nombre', 'anios_experiencia', 'cupo', 'habilidades',
                  'horarios', 'idiomas', 'estilos']


class AprendizForm(PerfilFormMixin, forms.ModelForm):
    habilidades_buscadas = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(), widget=forms.CheckboxSelectMultiple,
        error_messages={'required': 'Elige al menos una habilidad.'},
    )

    class Meta:
        model = Aprendiz
        fields = ['nombre', 'anios_experiencia', 'objetivo', 'habilidades_buscadas',
                  'horarios', 'idiomas', 'estilos']
