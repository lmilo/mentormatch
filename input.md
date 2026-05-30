---
title: Aplicación básica de match entre personas
---

El presente ejercicio busca una implementación muy cercana a una
aplicación moderna que cubre los siguientes temas:

-   Backend REST

-   Machine Learning

-   API

-   Base de datos

-   Persistencia

-   Entrenamiento

-   Predicción

Usando:

-   Django

-   Django REST framework

-   MySQL

-   scikit-learn

-   Pandas

-   NumPy

E integrando :

-   desarrollo web

-   APIs

-   persistencia

-   ciencia de datos

-   IA

# Objetivo del sistema

Se podrán crear una serie de usuarios que registren la siguiente
información:

-   edad

-   hobbies

-   música

-   deportes

-   personalidad

-   mascotas

-   intereses

Basados en la información anterior se buscará que La IA realice
Predicción de compatibilidad

**Para ello vamos a usar el siguiente STACK**

  -----------------------------------------------------------------------
  **Tecnología**               **Uso**
  ---------------------------- ------------------------------------------
  Django                       Backend

  DRF                          API REST

  MySQL                        Persistencia

  Pandas                       Dataset

  NumPy                        Operaciones

  Scikit-learn                 Machine Learning

  Joblib                       Guardar modelo
  -----------------------------------------------------------------------

# Algoritmos 

  -----------------------------------------------------------------------
  **Algoritmo**                    **Recomendado**
  -------------------------------- --------------------------------------
  Logistic Regression              MUY recomendado

  Decision Tree                    Excelente

  KNN                              Perfecto para similitud

  Random Forest                    Interesante

  Linear Regression                No ideal aquí
  -----------------------------------------------------------------------

## Logistic Regression

from sklearn.linear_model import LogisticRegression

Predice probabilidades: ¿Qué probabilidad hay de que dos personas hagan
match?

**Aprende qué variables aumentan o disminuyen la probabilidad.**

  -----------------------------------------------------------------------
  **Variable**                               **Impacto**
  ------------------------------------------ ----------------------------
  misma_musica                               aumenta

  mismo_deporte                              aumenta

  edad_diff grande                           disminuye
  -----------------------------------------------------------------------

**Fórmula matemática**

$$\mathbf{P(y = 1) =}\frac{\mathbf{1}}{\mathbf{1 +}\mathbf{e}^{\mathbf{- (}\mathbf{b}_{\mathbf{0}}\mathbf{+}\mathbf{b}_{\mathbf{1}}\mathbf{x}_{\mathbf{1}}\mathbf{+}\mathbf{b}_{\mathbf{2}}\mathbf{x}_{\mathbf{2}}\mathbf{+ \cdots +}\mathbf{b}_{\mathbf{n}}\mathbf{x}_{\mathbf{n}}\mathbf{)}}}$$

La IA calcula una puntuación matemática y luego la convierte en
probabilidad. Es fácil de entender, muy rápida , buena para
clasificación pero no aprende relaciones muy complejas

## KNN (K-Nearest Neighbors)

Busca personas parecidas: dime quiénes son tus vecinos más cercanos

Supongamos:

  ------------------------------------------------------------------------
  **Persona**           **Edad**        **Rock**        **Futbol**
  --------------------- --------------- --------------- ------------------
  Ana                   20              1               1

  Maria                 21              1               1

  Luis                  35              0               0
  ------------------------------------------------------------------------

**La IA calcula distancia**

Entre personas.

d=\\sqrt{(x_2-x_1)\^2+(y_2-y_1)\^2}

![](./image1.png){width="3.3752919947506563in"
height="1.8918307086614172in"}

-   distancia pequeña → parecidos

-   distancia grande → diferentes

Es Excelente para recomendaciones, pero Lento con MUCHOS datos

## Decision Tree

from sklearn.tree import DecisionTreeClassifier

Aprende reglas tipo: **árbol de decisiones.**

**Ejemplo**

¿Misma música?: SI

¿Edad cercana? SI

Entonces

MATCH

Es muy Facil para interpretar pero puede memorizar demasiado
(overfitting)

## Random Forest

Usa muchos árboles de decisión

El Random Forest (o Bosque Aleatorio) es un algoritmo de Machine
Learning supervisado que combinas múltiples \"árboles de decisión\" para
tomar decisiones más precisas y evitar errores. Funciona como un comité:
ante un problema, cada árbol da su predicción y la respuesta final se
elige por mayoría de votos (para clasificar) o promedio

# Creación del proyecto

## Crear entorno

python -m venv venv

Activar:

venv\\Scripts\\activate

## Instalar dependencias

pip install django

pip install djangorestframework

pip install mysqlclient

pip install pandas

pip install numpy

pip install scikit-learn

pip install joblib

django-cors-headers

matplotlib

o todo con un solo comando:

pip install django djangorestframework django-cors-headers mysqlclient
pandas numpy scikit-learn joblib matplotlib

## Crear proyecto Django

django-admin startproject smartmatch

Entrar

cd smartmatch

Crear app:

python manage.py startapp matchmaking

## Estructura recomendada

![](./image2.png){width="1.7168153980752405in"
height="2.933587051618548in"}

## Configurar MySQL

**Crear base de datos**

En MySQL:

CREATE DATABASE smartmatch_db;

**settings.py**

DATABASES = {

\'default\': {

\'ENGINE\': \'django.db.backends.mysql\',

\'NAME\': \'smartmatch_db\',

\'USER\': \'root\',

\'PASSWORD\': \'123456\',

\'HOST\': \'localhost\',

\'PORT\': \'3306\',

}

}

**INSTALLED_APPS**

INSTALLED_APPS = \[

\...

\'rest_framework\',

\'matchmaking\',

\]

## Crear modelo Persona

**models.py**

![](./image3.png){width="3.2252799650043746in"
height="2.591890857392826in"}

**Migraciones**

python manage.py makemigrations

python manage.py migrate

## Serializer DRF

**serializers.py**

from rest_framework import serializers

from .models import Person

class PersonSerializer(serializers.ModelSerializer):

class Meta:

model = Person

fields = \'\_\_all\_\_\'

## Crear API CRUD

**views.py**

from rest_framework import viewsets

from .models import Person

from .serializers import PersonSerializer

class PersonViewSet(viewsets.ModelViewSet):

queryset = Person.objects.all()

serializer_class = PersonSerializer

**urls.py app**

from rest_framework.routers import DefaultRouter

from .views import PersonViewSet

router = DefaultRouter()

router.register(r\'persons\', PersonViewSet)

urlpatterns = router.urls

**urls.py principal**

from django.urls import path, include

urlpatterns = \[

path(\'api/\', include(\'matchmaking.urls\')),

\]

**Resultado**

GET /api/persons/

POST /api/persons/

PUT /api/persons/1/

DELETE /api/persons/1/

**Construcción del dataset**

Con esto vamos a comenzar con la implementación de IA.

## Crear modelo MatchTraining

class MatchTraining(models.Model):

edad_diff = models.IntegerField()

mismo_deporte = models.IntegerField()

misma_musica = models.IntegerField()

misma_mascota = models.IntegerField()

misma_personalidad = models.IntegerField()

match = models.IntegerField()

**Ejemplo datos**

  -------------------------------------------------------------------------
  **edad_diff**   **mismo_deporte**      **misma_musica**       **match**
  --------------- ---------------------- ---------------------- -----------
  1               1                      1                      1

  7               0                      0                      0
  -------------------------------------------------------------------------

**Entrenamiento ML**

**train_model.py**

![](./image4.png){width="3.9670100612423447in"
height="6.15053258967629in"}

De acuerdo con esto:

**fit()**

con esto la IA:

-   aprende patrones

-   ajusta pesos

-   calcula probabilidades

Usando regresión logística:

$$P(y = 1) = \frac{1}{1 + e^{- (b_{0} + b_{1}x_{1} + b_{2}x_{2} + \cdots + b_{n}x_{n})}}$$

## Crear predictor

**predictor.py**

![](./image5.png){width="3.0919346019247596in"
height="2.383540026246719in"}

## Endpoint IA

**views.py**

\@api_view(\[\'POST\'\])

def predict_match(request):

    \# IDs recibidos

    persona1_id = request.data\[\'persona1_id\'\]

    persona2_id = request.data\[\'persona2_id\'\]

    \# Consultar personas

    p1 = Person.objects.get(id=persona1_id)

    p2 = Person.objects.get(id=persona2_id)

    \# Construir variables ML

    edad_diff = abs(p1.edad - p2.edad)

    mismo_deporte = int(

        p1.deporte == p2.deporte

    )

    misma_musica = int(

        p1.musica == p2.musica

    )

    misma_mascota = int(

        p1.mascota == p2.mascota

    )

    misma_personalidad = int(

        p1.personalidad == p2.personalidad

    )

    \# Vector IA

    datos = \[

        edad_diff,

        mismo_deporte,

        misma_musica,

        misma_mascota,

        misma_personalidad

    \]

    \# Predicción IA

    resultado = predecir_match(datos)

    \# Respuesta

    return Response({

        \"persona1\": p1.nombre,

        \"persona2\": p2.nombre,

        \"datos_modelo\": {

            \"edad_diff\": edad_diff,

            \"mismo_deporte\": mismo_deporte,

            \"misma_musica\": misma_musica,

            \"misma_mascota\": misma_mascota,

            \"misma_personalidad\": misma_personalidad

        },

        \"resultado_ia\": resultado

    })

\@api_view(\[\'GET\'\])

def top_matches(request, person_id):

    \# Persona base

    persona_base = Person.objects.get(id=person_id)

    \# Todas las demás personas

    personas = Person.objects.exclude(id=person_id)

    resultados = \[\]

    for persona in personas:

        \# Variables ML

        edad_diff = abs(

            persona_base.edad - persona.edad

        )

        mismo_deporte = int(

            persona_base.deporte == persona.deporte

        )

        misma_musica = int(

            persona_base.musica == persona.musica

        )

        misma_mascota = int(

            persona_base.mascota == persona.mascota

        )

        misma_personalidad = int(

            persona_base.personalidad == persona.personalidad

        )

        \# Vector IA

        datos = \[

            edad_diff,

            mismo_deporte,

            misma_musica,

            misma_mascota,

            misma_personalidad

        \]

        \# Predicción

        resultado_ia = predecir_match(datos)

        resultados.append({

            \"persona\": persona.nombre,

            \"probabilidad\":

                resultado_ia\[\"probabilidad\"\],

            \"match\":

                resultado_ia\[\"match\"\]

        })

    \# Ordenar por probabilidad

    resultados = sorted(

        resultados,

        key=lambda x: x\[\"probabilidad\"\],

        reverse=True

    )

    return Response(resultados)

Registramos en urls el top Matches

![](./image6.png){width="3.6253138670166227in"
height="3.0502646544181977in"}

Y nuestra urls principal quedaría de la siguiente manera:

![](./image7.png){width="3.3002865266841646in"
height="1.3751192038495188in"}

Con ello tenemos los siguientes endpoints:

-   /api/persons/ : para el CRUD de personas

-   /api/predict-match/: predicción de match

-   /api/top-matches/1/: predecir la compatibilidad con la persona 1

## Construcción del dataset para el entrenamiento.

Dentro del paquete ml creamos el archivo dataset_generator.py el cuál va
a obtener todas las personas que hemos registrado y con el va a
construir el matchtraing , que corresponde al dataset para nuestro
entrenamiento

from matchmaking.models import Person

from matchmaking.models import MatchTraining

def generar_dataset():

    \# Obtener todas las personas

    personas = list(Person.objects.all())

    \# Limpiar dataset anterior

    MatchTraining.objects.all().delete()

    \# Comparar todas las personas

    for i in range(len(personas)):

        for j in range(i + 1, len(personas)):

            p1 = personas\[i\]

            p2 = personas\[j\]

            \# Diferencia de edad

            edad_diff = abs(p1.edad - p2.edad)

            \# Comparaciones

            mismo_deporte = int(

                p1.deporte == p2.deporte

            )

            misma_musica = int(

                p1.musica == p2.musica

            )

            misma_mascota = int(

                p1.mascota == p2.mascota

            )

            misma_personalidad = int(

                p1.personalidad == p2.personalidad

            )

            \# Regla inicial de compatibilidad

            puntos = (

                mismo_deporte +

                misma_musica +

                misma_mascota +

                misma_personalidad

            )

            if puntos \>= 3 and edad_diff \<= 5:

                match = 1

            else:

                match = 0

            \# Guardar entrenamiento

            MatchTraining.objects.create(

                edad_diff=edad_diff,

                mismo_deporte=mismo_deporte,

                misma_musica=misma_musica,

                misma_mascota=misma_mascota,

                misma_personalidad=misma_personalidad,

                match=match

            )

    print(\"Dataset generado correctamente\")

## Entrenamiento del modelo

Recuerden siempre que cuando se afecta el model se deben hacer
migraciones.

Para generar el dataset realizamos lo siguiente:

python manage.py Shell

y en la shell escribimos

from matchmaking.ml.dataset_generator import generar_dataset

generar_dataset()

y luego entrenamos la IA

from matchmaking.ml.train_model import entrenar_modelo

entrenar_modelo()

con esto se crea el model.pkl

Nuestro flujo sería el siguiente:
