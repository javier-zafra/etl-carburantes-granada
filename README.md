# ETL de Precios de Carburantes en Granada (Python + PostgreSQL + Docker)

Proceso ETL en Python que descarga a diario los precios de carburantes de los municipios mas importantes del Área 
Metropolitana de Granada desde la API pública del Ministerio para la Transición Ecológica (MITECO), limpia los datos 
y los guarda en PostgreSQL.

## Cómo funciona

1. **Descarga (`requests`):** Consulta los datos de las estaciones de servicio de la provincia de Granada (`IDProvincia = 18`).

2. **Limpieza y filtrado (`pandas`):**
   - Selección y renombrado de las columnas principales (`id_estacion`, `marca`, `municipio`, `direccion`, `horario`, `precio_gasoleo_a`, `precio_gasolina_95`).
   - Conversión de los precios de texto con coma a número decimal, controlando los valores vacíos.
   - Creación de columnas de disponibilidad (`DISPONIBLE` / `NO DISPONIBLE`) según si cada carburante tiene precio informado.
   - Detección mediante expresión regular (`regex`) de las gasolineras con servicio 24 horas todos los días (`abierto_24h`).
   - Filtrado por los 19 municipios principales del Área Metropolitana de Granada.

3. **Carga en base de datos (`SQLAlchemy` + `PostgreSQL`):**
   - Creación automática de la tabla `gasolineras_granada` con clave primaria compuesta `(fecha_consulta, id_estacion)`.
   - Carga mediante *Upsert* (`INSERT ... ON CONFLICT DO UPDATE`) para actualizar precios u horarios si se ejecuta varias veces el mismo día sin duplicar filas.

4. **Contenedores (`Docker Compose`):**
   - Orquestación de PostgreSQL 16 (con `healthcheck` y volumen persistente para conservar el histórico) junto con el contenedor de la aplicación Python.

## Archivos del proyecto

- `etl_granada.py`: Script principal con la descarga, limpieza y carga en PostgreSQL.
- `Dockerfile`: Imagen basada en `python:3.11-slim` con las dependencias instaladas.
- `docker-compose.yml`: Configuración de los servicios `db` (PostgreSQL) y `etl_app` (Python), red interna y volumen de datos.
- `requirements.txt`: Librerías utilizadas (`requests`, `pandas`, `sqlalchemy`, `psycopg2-binary`).

## Cómo ejecutarlo

Es necesario tener **Docker Desktop** instalado y abierto.

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/javier-zafra/etl-carburantes-granada
   cd etl-carburantes-granada
   ```

2. Construir la imagen, ejecutar el proceso y cerrar los contenedores manteniendo el histórico guardado:
   ```bash
   docker compose up --build --abort-on-container-exit --exit-code-from etl_app
   docker compose down
   ```

   *(Si quieres borrar también el volumen con los datos guardados y empezar desde cero: `docker compose down -v`)*.
