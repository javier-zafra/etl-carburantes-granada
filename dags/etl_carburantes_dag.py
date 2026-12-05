import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.docker.operators.docker import DockerOperator
from docker.types import Mount

RUTA_DBT_HOST = os.path.abspath("/opt/airflow/dags/../dbt_carburantes_granada")

default_args = {
    'owner': 'Javier Zafra',
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2)
}


with DAG(
    dag_id="etl_carburantes_granada_diario",
    default_args=default_args,
    description="Pipeline ELT diario: Gasolineras Granada + Brent + EUR/USD -> dbt -> Tests",
    schedule="0 8 * * *",  # Todos los días a las 08:00 AM
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["elt", "granada", "dbt", "postgres"],
) as dag:

    # 1. Tareas de Extracción
    extraer_datos_gasolineras = DockerOperator(
        task_id="extraer_datos_gasolineras_granada",
        image="etl-carburantes-granada-etl_app:latest",
        command="python etl_gasolineras_granada.py",
        network_mode="etl-carburantes-granada_default",
        environment={
            "DB_URL": "postgresql://etl_user:etl_password@db:5432/carburantes_db",
        },
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )

    extraer_datos_brent = DockerOperator(
        task_id="extraer_datos_Brent",
        image="etl-carburantes-granada-etl_app:latest",
        command="python etl_cotizacion_brent_diaria.py",
        network_mode="etl-carburantes-granada_default",
        environment={
            "DB_URL": "postgresql://etl_user:etl_password@db:5432/carburantes_db",
            "FRED_API_KEY": os.getenv("FRED_API_KEY", ""),
        },
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )

    extraer_datos_tipo_cambio_eur_dolar = DockerOperator(
        task_id="extraer_datos_tipo_cambio_eur_dolar",
        image="etl-carburantes-granada-etl_app:latest",
        command="python etl_cambio_eur_dolar.py",
        network_mode="etl-carburantes-granada_default",
        environment={
            "DB_URL": "postgresql://etl_user:etl_password@db:5432/carburantes_db",
        },
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )
    
    # 2. Transformación con dbt
    transformar_dbt = DockerOperator(
        task_id="ejecutar_dbt_run",
        image="ghcr.io/dbt-labs/dbt-postgres:1.9.0",
        command="run",
        working_dir="/usr/app",
        network_mode="etl-carburantes-granada_default",
        environment={"DBT_PROFILES_DIR": "/usr/app"},
        mounts=[
            Mount(
                source="C:/Users/zafri/Desktop/Proyectos data engineer/etl-carburantes-granada/dbt_carburantes_granada",
                target="/usr/app",
                type="bind",
            )
        ],
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )

    # 3. Auditoría de calidad con dbt test
    testear_dbt = DockerOperator(
        task_id="ejecutar_dbt_test",
        image="ghcr.io/dbt-labs/dbt-postgres:1.9.0",
        command="test",
        working_dir="/usr/app",
        network_mode="etl-carburantes-granada_default",
        environment={"DBT_PROFILES_DIR": "/usr/app"},
        mounts=[
            Mount(
                source="C:/Users/zafri/Desktop/Proyectos data engineer/etl-carburantes-granada/dbt_carburantes_granada",
                target="/usr/app",
                type="bind",
            )
        ],
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )
        
    [extraer_datos_gasolineras, extraer_datos_brent, extraer_datos_tipo_cambio_eur_dolar] >> transformar_dbt >> testear_dbt   
