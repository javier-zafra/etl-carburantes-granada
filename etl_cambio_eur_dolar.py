"""
Pipeline ETL para la extracción, limpieza y carga en PostgreSQL
del tipo de cambio oficial diario EUR/DOLAR desde la API del Banco Central Europeo (BCE).
"""

import logging
import os
from datetime import date, timedelta

import pandas as pd
import requests
from sqlalchemy import create_engine, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)




fecha_inicio = (date.today() - timedelta(days=14)).isoformat()

URL_EUR_DOLAR = (
    "https://" + "data-api.ecb." + "europa.eu/service/data/EXR/D.USD.EUR.SP00.A"
    f"?format=jsondata&detail=dataonly&startPeriod={fecha_inicio}"
)


def descargar_datos() -> list[dict]:
    logging.info("Descargando tipo de cambio EUR/DOLAR del BCE")
    resp = requests.get(URL_EUR_DOLAR, timeout=15)
    resp.raise_for_status()
    datos_descargados = resp.json()
    
    fechas = datos_descargados["structure"]["dimensions"]["observation"][0]["values"]
    tipo_cambio = datos_descargados["dataSets"][0]["series"]["0:0:0:0:0"]["observations"]

    datos = []
    for indice, valor in tipo_cambio.items():
        indice = int(indice)
        datos.append({
            "date": fechas[indice]["id"],
            "value": valor[0],
        })
    return datos


def limpiar_datos(lista_tipo_cambio: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(lista_tipo_cambio)

    columnas = {
        "date": "fecha",
        "value": "tipo_cambio",
    }
    df = df[list(columnas.keys())].rename(columns=columnas)

    # Normalizar tipo de datos
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    df["tipo_cambio"] = pd.to_numeric(df["tipo_cambio"], errors="coerce")

    # Eliminar días festivos sin cotización ('.') y quedarse con el último precio válido
    df = df.dropna(subset=["tipo_cambio"]).sort_values("fecha").tail(1).copy()
    df["fecha"] = date.today()
    
    logging.info("El tipo de cambio al dia %s es: %.2f.", df["fecha"].iloc[0], df["tipo_cambio"].iloc[0])
    return df


def guardar_en_postgres(df_tipo_cambio: pd.DataFrame) -> None:
    db_url = os.getenv("DB_URL")
    if not db_url:
        raise ValueError("La variable de entorno DB_URL no está definida.")

    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            text("""
                CREATE TABLE IF NOT EXISTS tipo_cambio_euro_dolar (
                    fecha DATE,
                    valor_tipo_cambio NUMERIC(6,3),
                    PRIMARY KEY (fecha)
                );
            """)
        )

        upsert_sql = text("""
            INSERT INTO tipo_cambio_euro_dolar (
                fecha, valor_tipo_cambio
            )
            VALUES (
                :fecha, :valor_tipo_cambio
            )
            ON CONFLICT (fecha)
            DO UPDATE SET
                valor_tipo_cambio = EXCLUDED.valor_tipo_cambio
        """)

        for _, fila in df_tipo_cambio.iterrows():
            conn.execute(
                upsert_sql,
                {
                    "fecha": fila["fecha"],
                    "valor_tipo_cambio": fila["tipo_cambio"]
                },
            )

        logging.info("Carga completada en PostgreSQL.")
        
        fila = conn.execute(
            text("""
                SELECT fecha, valor_tipo_cambio
                FROM tipo_cambio_euro_dolar
                WHERE fecha = :fecha;
            """),
            {"fecha": date.today()},
        ).fetchone()

        logging.info("DATO GUARDADO EN LA TABLA tipo_cambio_euro_dolar")
        if fila:
            logging.info(" %s -> %.4f", fila[0], fila[1])


if __name__ == "__main__":
    datos_brutos = descargar_datos()
    df_limpio = limpiar_datos(datos_brutos)
    guardar_en_postgres(df_limpio)


