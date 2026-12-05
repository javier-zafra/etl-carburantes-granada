# Pipeline ELT de Carburantes en Granada y Cotización del Brent (Python + dbt + Airflow + PostgreSQL + Docker)

Proceso ELT completo que descarga a diario los precios de carburantes de los 19 municipios más importantes del Área Metropolitana de Granada junto con la cotización internacional del barril de Brent y el tipo de cambio EUR/USD, transforma los datos en PostgreSQL mediante dbt y automatiza la ejecución diaria con Apache Airflow.

## Cómo funciona

1. **Extracción y carga cruda (`Python` + `requests` + `pandas` + `SQLAlchemy`):**
   - **Gasolineras (`etl_gasolineras_granada.py`):** Consulta los datos de la provincia de Granada (`IDProvincia = 18`) en la API pública del MITECO, limpia precios con coma decimal, detecta estaciones 24 horas mediante expresiones regulares (`abierto_24h`), filtra los 19 municipios del Área Metropolitana y carga en la tabla `gasolineras_granada`.
   - **Petróleo Brent (`etl_cotizacion_brent_diaria.py`):** Descarga la cotización diaria del barril de Brent en dólares desde la API de la Reserva Federal (FRED) y la guarda en la tabla `brent`.
   - **Tipo de cambio (`etl_cambio_eur_dolar.py`):** Descarga el tipo de cambio oficial EUR/DOLAR desde la API del Banco Central Europeo (BCE) y lo guarda en la tabla `tipo_cambio_euro_dolar`.
   - Todas las cargas en el esquema `public` utilizan clave primaria y *Upsert* (`INSERT ... ON CONFLICT DO UPDATE`) para actualizar los valores del día sin duplicar filas si el proceso se lanza varias veces.

2. **Transformación y calidad de datos (`dbt Core`):**
   - **Staging (`views`):** Vistas de limpieza y estandarización de nombres (`stg_gasolineras`, `stg_brent`, `stg_cambio_eur_dolar`).
   - **Intermediate (`view`):** Vista que une las tres fuentes por fecha y convierte el precio del barril de Brent de dólares a euros por litro (`int_carburantes_brent_unidos`).
   - **Marts (`tables`):** Cuatro tablas finales materializadas en el esquema `datos_analisis` listas para consulta y visualización:
     - `fct_carburantes_vs_brent`: Precio diario por estación, diferencial bruto (€/litro) frente al petróleo crudo y porcentaje que representa la materia prima sobre el precio final.
     - `agg_resumen_diario_municipios`: Precios medios, mínimos, máximos y ahorro máximo por depósito de 50 litros dentro de cada municipio.
     - `agg_promedio_dia`: Serie temporal diaria con variaciones porcentuales respecto al día anterior (`LAG`) y medias móviles suavizadas a 7 días.
     - `dim_ranking_estaciones`: Perfil histórico de cada estación, diferencia respecto a la media de su localidad y puesto en el ranking municipal (`DENSE_RANK`).
   - **Tests (`sources.yml` y `schema.yml`):** Batería de 23 pruebas automáticas (`not_null` y `unique`) que validan tanto los datos crudos como las tablas finales.

3. **Orquestación (`Apache Airflow`):**
   - DAG diario (`etl_carburantes_granada_diario`) programado a las 08:00 AM que utiliza `DockerOperator` para lanzar en contenedores aislados las tres extracciones en paralelo, seguidas de `dbt run` y `dbt test`.

4. **Infraestructura (`Docker Compose`):**
   - Servicios separados para PostgreSQL 16 (con volúmenes persistentes para conservar el histórico), los extractores Python, dbt y Apache Airflow (`LocalExecutor`).

## Archivos del proyecto

- `etl_gasolineras_granada.py`: Extracción y limpieza de precios de surtidor (MITECO).
- `etl_cotizacion_brent_diaria.py`: Extracción de cotización diaria del Brent (FRED).
- `etl_cambio_eur_dolar.py`: Extracción del tipo de cambio oficial EUR/USD (BCE).
- `dags/etl_carburantes_dag.py`: Definición del flujo diario y dependencias en Airflow.
- `dbt_carburantes_granada/`: Proyecto dbt con los modelos (`staging`, `intermediate`, `marts`), configuración y tests.
- `Dockerfile`: Imagen base de Python 3.11 para los scripts de extracción.
- `Dockerfile.airflow`: Imagen de Apache Airflow 2.10 con el proveedor de Docker instalado.
- `docker-compose.yml`: Definición de todos los contenedores, red interna y volúmenes persistentes.
- `requirements.txt`: Librerías de Python utilizadas (`requests`, `pandas`, `sqlalchemy`, `psycopg2-binary`).

## Cómo ejecutarlo

Es necesario tener **Docker Desktop** instalado y abierto, además de una clave gratuita de la API de [FRED](https://stlouisfed.org).

1. Clonar el repositorio y entrar en la carpeta:
   ```bash
   git clone https://github.com/javier-zafra/etl-carburantes-granada
   cd etl-carburantes-granada
   ```

2. Crear un archivo `.env` en la raíz con tu clave de FRED:
   ```bash
   FRED_API_KEY=tu_clave_de_32_caracteres
   ```

3. Construir las imágenes y levantar los servicios en segundo plano:
   ```bash
   docker compose up -d --build
   ```

4. Acceder al panel web de Airflow en `http://localhost:8080` (usuario `admin`, contraseña `admin`), activar el DAG `etl_carburantes_granada_diario` y lanzarlo manualmente si se desea ejecutar al momento.

5. Consultar las tablas finales en PostgreSQL (`localhost:5432`, base de datos `carburantes_db`, esquema `datos_analisis`).

*(Para detener los contenedores conservando el histórico acumulado: `docker compose down`. Si quieres borrar también los volúmenes de datos y empezar desde cero: `docker compose down -v`)*.
