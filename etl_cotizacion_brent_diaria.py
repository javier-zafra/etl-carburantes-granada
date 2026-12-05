"""
Pipeline ETL para la extracción, limpieza y carga en PostgreSQL
del precio diario del barril de petroleo Brent en dolares desde la API oficial de FRED.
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


fred_api_key = os.getenv("FRED_API_KEY", "").strip()
if not fred_api_key:
    raise ValueError("La variable de entorno FRED_API_KEY no está definida.")

fecha_inicio = (date.today() - timedelta(days=14)).isoformat()

URL_BRENT = f"https://api.stlouisfed.org/fred/series/observations?series_id=DCOILBRENTEU&api_key={fred_api_key}&file_type=json&observation_start={fecha_inicio}"


def descargar_datos() -> list[dict]:
    logging.info("Descargando datos del brent")
    resp = requests.get(URL_BRENT, timeout=15)
    resp.raise_for_status()
    return resp.json()["observations"]


def limpiar_datos(lista_Brent: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(lista_Brent)

    columnas = {
        "date": "fecha",
        "value": "precio_brent_dolares",
    }
    df = df[list(columnas.keys())].rename(columns=columnas)

    # Normalizar tipo de datos
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    df["precio_brent_dolares"] = pd.to_numeric(df["precio_brent_dolares"], errors="coerce")

    # Eliminar días festivos sin cotización ('.') y quedarse con el último precio válido
    df = df.dropna(subset=["precio_brent_dolares"]).sort_values("fecha").tail(1).copy()
    df["fecha"] = date.today()
    
    logging.info("El precio del día %s descargado es: %.2f$.", df["fecha"].iloc[0], df["precio_brent_dolares"].iloc[0])
    return df


def guardar_en_postgres(df_brent: pd.DataFrame) -> None:
    db_url = os.getenv("DB_URL")
    if not db_url:
        raise ValueError("La variable de entorno DB_URL no está definida.")

    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            text("""
                CREATE TABLE IF NOT EXISTS brent (
                    fecha DATE,
                    precio_brent_dolares NUMERIC(6,3),
                    PRIMARY KEY (fecha)
                );
            """)
        )

        upsert_sql = text("""
            INSERT INTO brent (
                fecha, precio_brent_dolares
            )
            VALUES (
                :fecha, :precio_brent_dolares
            )
            ON CONFLICT (fecha)
            DO UPDATE SET
                precio_brent_dolares = EXCLUDED.precio_brent_dolares
        """)

        for _, fila in df_brent.iterrows():
            conn.execute(
                upsert_sql,
                {
                    "fecha": fila["fecha"],
                    "precio_brent_dolares": fila["precio_brent_dolares"]
                },
            )

        logging.info("Carga completada en PostgreSQL.")
        
        fila = conn.execute(text("""
            SELECT fecha, precio_brent_dolares
            FROM brent;
            """),
            {"fecha": date.today()},
        ).fetchone()


        logging.info("DATO GUARDADO EN LA TABLA brent")
        
    if fila:
            logging.info("%s -> %.4f", fila[0], fila[1])


if __name__ == "__main__":
    datos_brutos = descargar_datos()
    df_limpio = limpiar_datos(datos_brutos)
    guardar_en_postgres(df_limpio)


