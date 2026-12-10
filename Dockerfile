FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# La clave solo existe durante el build para que collectstatic pase la validacion.
RUN DJANGO_SECRET_KEY=solo-build python manage.py collectstatic --noinput

# Migra, siembra y entrena solo si la base esta vacia, y levanta gunicorn.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py bootstrap_demo && exec gunicorn smartmatch.wsgi --bind 0.0.0.0:${PORT:-8110} --workers 1 --timeout 120"]
