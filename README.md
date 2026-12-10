# MentorMatch

Asigna cada aprendiz al mentor que más probablemente le sirva. Un modelo entrenable puntúa cada par,
**explica qué categorías pesaron** en cada recomendación y reparte a todos respetando el cupo de cada mentor.
Aprende de las valoraciones de las sesiones.

![Top-3 de mentores con la explicación por categoría](docs/img/recomendaciones.png)

> Todos los datos son sintéticos. El proyecto nació como un ejercicio de clase de matching entre personas
> (el enunciado original está en [`docs/origen.md`](docs/origen.md)) y se reconvirtió en un producto.
> Mira [Estado honesto](#estado-honesto).

**Demo:** pendiente de publicar (Render + Neon). El plan gratuito de Render duerme la app tras 15 minutos
sin tráfico: la primera petición tarda cerca de un minuto.

## Qué hace

1. **Registras** mentores (qué ofrecen, cupo, horarios, idiomas, estilo) y aprendices (qué buscan).
2. **Pides el top-3** de un aprendiz: cada mentor trae su probabilidad de sesión exitosa y una barra por
   categoría que muestra cuánto sumó o restó frente a un par promedio.
3. **Asignas a todos** de una vez: el reparto óptimo maximiza la probabilidad total sin pasarse del cupo.
4. **Valoras la sesión** (1 a 5) y **reentrenas**: cada valoración es una etiqueta nueva. Cada entrenamiento
   queda guardado como una versión del modelo.

![Evaluación del modelo frente a los baselines](docs/img/modelo.png)

## Stack

Django 5.1 · Django REST Framework · scikit-learn · SciPy · Postgres 16 · htmx (sin build de frontend) ·
WhiteNoise · Gunicorn · pytest · ruff · GitHub Actions.

## Cómo correrlo

Requiere Python 3.12 (`mise install`) y Docker.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env              # valores de desarrollo local
docker compose up -d              # Postgres en el puerto 5450

python manage.py migrate
python manage.py seed_data        # catálogo, mentores, aprendices y valoraciones sintéticas
python manage.py train            # entrena y activa una versión del modelo
python manage.py runserver 8110   # http://127.0.0.1:8110
```

Sin `DATABASE_URL` usa SQLite, útil para correr los tests rápido. Para correrlo todo:

```bash
ruff check . && pytest
```

### API

| Método y ruta | Qué hace |
|---|---|
| `GET /api/aprendices/<id>/matches/?k=3` | Mejores mentores con la explicación por categoría |
| `POST /api/asignacion/` `{"reiniciar": false, "umbral": 0.5}` | Asigna a los pendientes con el reparto óptimo |
| `POST /api/valoraciones/` `{"aprendiz", "mentor", "puntaje"}` | Guarda una sesión valorada (congela las features) |
| `GET /api/modelo/` · `POST /api/modelo/entrenar/` | Versión activa y métricas · reentrenar |
| `/api/mentores/`, `/api/aprendices/`, `/api/skills/` | CRUD con validación |
| `GET /api/salud/` | Salud del servicio y de la base |

## Decisiones técnicas

**Por qué cobertura y no solo Jaccard.** La relación es asimétrica: el aprendiz *busca* y el mentor *ofrece*.
La señal principal es la **cobertura** (qué parte de lo que busca queda cubierta). El Jaccard sobrevive como
feature secundaria porque penaliza a mentores con perfiles muy dispersos. Las otras features son horario,
idioma, estilo, brecha de experiencia y cupo libre del mentor.

**Por qué regresión logística.** Es lineal en el logit, así que la explicación es *exacta*, no una
aproximación: la contribución de cada feature es `coeficiente × valor estandarizado`, y
`intercepto + suma de contribuciones = logit(probabilidad)`. Hay un test que lo verifica.

**Evaluación.** El ejercicio original etiquetaba los pares con una regla calculada con las mismas features que
recibía el modelo, así que cualquier accuracy era trivial. Aquí las etiquetas salen de pesos ocultos más ruido
que el modelo no ve, y se evalúa con:

- Split por aprendiz (`GroupShuffleSplit`): nunca aparece el mismo aprendiz en train y en test.
- Dos baselines sobre el mismo test: la regla ingenua (solo cobertura) y un orden aleatorio.
- ROC-AUC, PR-AUC, Brier y precision@3 (acertar en el top-3 que ve el coordinador).

| Semilla 42, 800 valoraciones | ROC-AUC | PR-AUC | Precisión@3 |
|---|---|---|---|
| Modelo | 0,75 | 0,70 | 0,64 |
| Solo cobertura | 0,58 | 0,48 | 0,51 |
| Aleatorio | 0,53 | 0,44 | 0,41 |

Un test exige que el modelo supere al baseline de cobertura por al menos 0,05 de ROC-AUC.

**Asignación óptima.** Cada mentor se replica tantas veces como cupo libre tenga y se resuelve un problema de
asignación lineal (`scipy.optimize.linear_sum_assignment`). Un top-1 voraz satura a los mentores populares; un
test comprueba que el óptimo nunca pierde contra el voraz.

**Dónde vive el modelo.** En la tabla `ModelVersion` (binario `joblib` + métricas + coeficientes + semilla).
El disco de Render es efímero, así que un `.pkl` en disco se perdería en cada despliegue. Si no hay versión
activa, se entrena con semilla fija en el primer uso.

**Postgres en lugar de MySQL.** Render no ofrece MySQL gratuito y Neon da Postgres sin caducidad. El enunciado
original pedía MySQL; el motivo del cambio está en [`docs/origen.md`](docs/origen.md).

**Htmx en lugar de un frontend aparte.** Un solo servicio, un solo arranque en frío y sin CORS. Son tres
pantallas.

## Despliegue

Render (Docker) + Neon. Pasos en [`DESPLIEGUE.md`](DESPLIEGUE.md).

## Estado honesto

- **Los datos son sintéticos.** Las métricas dicen que el modelo recupera los pesos ocultos del simulador, no
  que prediga el éxito de mentorías reales. Con datos reales serían otras.
- **No hay autenticación.** Es una demo con datos ficticios: cualquiera puede registrar, asignar y reentrenar
  (las operaciones costosas llevan límite de 20 por minuto).
- La carga del mentor se calcula al puntuar; durante el reparto no se actualiza paso a paso (el cupo sí se respeta).
- Nació como un ejercicio de clase. La reconversión reescribió el dominio, el etiquetado, la evaluación y la UI;
  se conservó la idea de features de afinidad más un modelo entrenable.

<details>
<summary>English summary</summary>

**MentorMatch** matches mentees to mentors. A trainable logistic regression scores every pair, explains which
feature groups drove each recommendation (contributions are exact because the model is linear in the logit),
and an optimal assignment (Hungarian algorithm via SciPy) distributes everyone while respecting each mentor's
capacity. Session ratings become new training labels; every training run is stored as a model version in the
database.

Stack: Django 5.1, DRF, scikit-learn, SciPy, Postgres, htmx, pytest, GitHub Actions.

Evaluation uses a group split by mentee and two baselines (coverage-only rule and random). On synthetic data
(seed 42) the model reaches ROC-AUC 0.75 vs 0.58 for the coverage-only baseline.

**Honest status:** all data is synthetic; the project started as a university exercise
(see `docs/origen.md`) whose labels were circular (derived from the same features the model received). Metrics
show the model recovers the simulator's hidden weights, not real-world mentoring outcomes. There is no
authentication.

Run: `docker compose up -d`, `python manage.py migrate seed_data train runserver 8110`.

</details>

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
