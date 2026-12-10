# Despliegue

Dos servicios gratuitos, mismo patrón que `gestion-glosas`:

| Pieza | Servicio | Por qué |
|---|---|---|
| Aplicación | **Render** (Docker, plan Free) | Corre el `Dockerfile` tal cual |
| Base de datos | **Neon** (Free) | El Postgres gratuito de Render expira a los 30 días |

> **Arranque en frío.** Con el plan gratuito Render duerme la app tras 15 minutos sin tráfico y la siguiente
> petición tarda cerca de un minuto. Con la base vacía el primer arranque también migra, siembra y entrena
> (unos 30 s extra).

## 1. Base de datos: Neon

1. Crea un proyecto en [neon.tech](https://neon.tech), en la región más cercana a Render (`us-west-2` si Render va en Oregon).
2. Copia la cadena de conexión *pooled*; debe terminar en `?sslmode=require`.

## 2. Aplicación: Render

1. **New → Blueprint** y conecta este repositorio; Render lee `render.yaml`.
2. Rellena `DATABASE_URL` con la cadena de Neon. `DJANGO_SECRET_KEY` la genera Render.
3. El arranque ejecuta `migrate` y `bootstrap_demo`, que solo siembra y entrena si la base está vacía.

## Verificación

```bash
curl https://<tu-servicio>.onrender.com/api/salud/
# {"estado":"ok","baseDeDatos":"ok"}
```

Abre `/`, entra a un aprendiz y comprueba que aparecen tres mentores con su explicación.
