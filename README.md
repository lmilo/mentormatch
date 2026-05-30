# SmartMatch — Predicción de compatibilidad entre personas

API REST en Django + DRF que predice la compatibilidad ("match") entre personas
usando un modelo de Machine Learning (regresión logística, scikit-learn).

Proyecto basado en el ejercicio de clase, con una **mejora del modelo**: cada
persona puede tener **varias preferencias por categoría** y la predicción usa
**similitud de Jaccard** en lugar de igualdad exacta.

## La mejora respecto al ejercicio base

| | Ejercicio base | Este proyecto |
|---|---|---|
| Preferencias | Un solo valor por campo (`musica`, `deporte`…) | Varias por categoría (M2M a un catálogo `Preference`) |
| Features ML | Binarias por igualdad (`misma_musica = 0/1`) | Similitud de Jaccard continua `[0,1]` por categoría |
| Señal del modelo | Pobre (todo 0/1) | Rica (gradiente de afinidad) |

**Por qué mejora la predicción:** con un solo valor, dos personas con gustos
`{Rock, Pop, Jazz}` y `{Pop, Jazz, Salsa}` se consideraban distintas
(`misma_musica = 0`) aunque comparten 2 de 4. Con Jaccard la afinidad es
`|A∩B| / |A∪B| = 2/4 = 0.5`, dándole al modelo un valor que sí refleja la
realidad. Esto se aplica a las 6 categorías (música, deporte, hobby, mascota,
interés, personalidad), por lo que el vector de features pasa de binario a continuo.

## Stack

Django · Django REST Framework · MySQL 8 (Docker) · scikit-learn · pandas · numpy · joblib · PyMySQL

## Puesta en marcha

```bash
# 1. Entorno y dependencias
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Variables de entorno
cp .env.example .env

# 3. Base de datos MySQL en Docker
docker compose up -d

# 4. Migraciones
python manage.py migrate

# 5. Datos de ejemplo (catálogo de preferencias + personas)
python manage.py seed_data

# 6. Generar dataset y entrenar el modelo (crea model.pkl)
python manage.py train

# 7. Levantar el servidor
python manage.py runserver
```

> El driver de MySQL es **PyMySQL** (no `mysqlclient`) para evitar compilación
> nativa. La base de datos sigue siendo MySQL 8.

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET/POST | `/api/persons/` | CRUD de personas |
| GET/PUT/DELETE | `/api/persons/{id}/` | Detalle de persona |
| GET/POST | `/api/preferences/` | Catálogo de preferencias |
| POST | `/api/predict-match/` | Predice match entre dos personas |
| GET | `/api/top-matches/{id}/` | Ranking de compatibilidad con la persona `id` |

### Ejemplos

Crear persona con preferencias (por id del catálogo):

```bash
curl -X POST http://localhost:8000/api/persons/ \
  -H 'Content-Type: application/json' \
  -d '{"nombre": "Tomas", "edad": 25, "preferencia_ids": [1, 3, 7]}'
```

Predecir match:

```bash
curl -X POST http://localhost:8000/api/predict-match/ \
  -H 'Content-Type: application/json' \
  -d '{"persona1_id": 1, "persona2_id": 5}'
```

Respuesta (las similitudes son continuas, no 0/1):

```json
{
  "persona1": "Ana",
  "persona2": "Elena",
  "datos_modelo": {
    "edad_diff": 1,
    "sim_musica": 1.0,
    "sim_deporte": 1.0,
    "sim_hobby": 1.0,
    "sim_mascota": 1.0,
    "sim_interes": 1.0,
    "sim_personalidad": 1.0
  },
  "resultado_ia": { "probabilidad": 0.93, "match": 1 }
}
```

Top matches:

```bash
curl http://localhost:8000/api/top-matches/1/
```

## Estructura

```
smartmatch/            # configuración del proyecto Django
matchmaking/
├── models.py          # Preference, Person (M2M), MatchTraining (features float)
├── serializers.py
├── views.py           # CRUD + predict_match + top_matches
├── urls.py
├── ml/
│   ├── features.py            # jaccard() + construir_features() (reuso central)
│   ├── dataset_generator.py   # arma MatchTraining desde los pares de personas
│   ├── train_model.py         # LogisticRegression -> model.pkl
│   └── predictor.py           # carga model.pkl y predice
└── management/commands/
    ├── seed_data.py           # catálogo + personas de ejemplo
    └── train.py               # generar_dataset() + entrenar_modelo()
```

## Flujo del modelo

```
personas registradas
      │  generar_dataset()  (features Jaccard por par + etiqueta heurística)
      ▼
   MatchTraining
      │  entrenar_modelo()  (LogisticRegression.fit)
      ▼
   model.pkl
      │  predecir_match(features)
      ▼
probabilidad de match
```
