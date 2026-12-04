"""
Pipeline ETL para la extracción, limpieza y carga incremental en PostgreSQL
de los precios diarios de carburantes en el Área Metropolitana de Granada.
"""

import logging
import os
from datetime import date

import pandas as pd
import requests
from sqlalchemy import create_engine, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

URL_GASOLINERAS_GRANADA = "https://energia.serviciosmin.gob.es/ServiciosRestCarburantes/PreciosCarburantes/EstacionesTerrestres/FiltroProvincia/18"

MUNICIPIOS_AREA_METROPOLITANA = [
    "Granada",
    "Gabias (Las)",
    "Armilla",
    "Maracena",
    "Albolote",
    "Atarfe",
    "Zubia (La)",
    "Ogíjares",
    "Churriana de la Vega",
    "Peligros",
    "Santa Fe",
    "Huétor Vega",
    "Vegas del Genil",
    "Cúllar Vega",
    "Cájar",
    "Monachil",
    "Gójar",
    "Pulianas",
    "Jun",
]


def descargar_datos() -> list[dict]:
    logging.info("Descargando datos desde la API oficial del MITECO...")
    resp = requests.get(URL_GASOLINERAS_GRANADA, timeout=15)
    resp.raise_for_status()
    return resp.json()["ListaEESSPrecio"]


def limpiar_datos(lista_gasolineras: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(lista_gasolineras)

    columnas = {
        "IDEESS": "id_estacion",
        "Rótulo": "marca",
        "Municipio": "municipio",
        "Dirección": "direccion",
        "Horario": "horario",
        "Precio Gasoleo A": "precio_gasoleo_a",
        "Precio Gasolina 95 E5": "precio_gasolina_95",
    }
    df = df[list(columnas.keys())].rename(columns=columnas)

    # Normalizar formatos decimales locales a tipo numérico
    for col in ["precio_gasoleo_a", "precio_gasolina_95"]:
        df[col] = pd.to_numeric(df[col].str.replace(",", "."), errors="coerce")

    # Indicadores de disponibilidad por tipo de carburante
    df["estado_gasoleo_a"] = df["precio_gasoleo_a"].apply(
        lambda x: "NO DISPONIBLE" if pd.isna(x) else "DISPONIBLE"
    )
    df["estado_gasolina_95"] = df["precio_gasolina_95"].apply(
        lambda x: "NO DISPONIBLE" if pd.isna(x) else "DISPONIBLE"
    )

    # Filtrar por los municipios del Área Metropolitana de Granada
    df_filtrado = df[df["municipio"].isin(MUNICIPIOS_AREA_METROPOLITANA)].copy()

    # Detectar estaciones con servicio continuo 24 horas
    df_filtrado["abierto_24h"] = df_filtrado["horario"].str.contains(
        r"(?:L-D|L):\s*(?:24H|00:00-23:59|00:00-24:00)",
        case=False,
        na=False,
        regex=True,
    )

    df_filtrado["fecha_consulta"] = date.today()
    logging.info("Registros filtrados y normalizados: %d estaciones.", len(df_filtrado))
    return df_filtrado


def guardar_en_postgres(df_gasolineras: pd.DataFrame) -> None:
    db_url = os.getenv("DB_URL")
    if not db_url:
        raise ValueError("La variable de entorno DB_URL no está definida.")

    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            text("""
                CREATE TABLE IF NOT EXISTS gasolineras_granada (
                    fecha_consulta DATE,
                    id_estacion VARCHAR(20),
                    marca VARCHAR(100),
                    municipio VARCHAR(100),
                    direccion VARCHAR(200),
                    horario VARCHAR(100),
                    abierto_24h BOOLEAN,
                    precio_gasoleo_a NUMERIC(6,3),
                    estado_gasoleo_a VARCHAR(20),
                    precio_gasolina_95 NUMERIC(6,3),
                    estado_gasolina_95 VARCHAR(20),
                    PRIMARY KEY (fecha_consulta, id_estacion)
                );
            """)
        )

        upsert_sql = text("""
            INSERT INTO gasolineras_granada (
                fecha_consulta, id_estacion, marca, municipio, direccion,
                horario, abierto_24h, precio_gasoleo_a, estado_gasoleo_a,
                precio_gasolina_95, estado_gasolina_95
            )
            VALUES (
                :fecha, :id, :marca, :muni, :dir,
                :hora, :abierto_24h, :gasoleo, :estado_gasoleo,
                :gasolina, :estado_gasolina
            )
            ON CONFLICT (fecha_consulta, id_estacion)
            DO UPDATE SET
                horario = EXCLUDED.horario,
                abierto_24h = EXCLUDED.abierto_24h,
                precio_gasoleo_a = EXCLUDED.precio_gasoleo_a,
                estado_gasoleo_a = EXCLUDED.estado_gasoleo_a,
                precio_gasolina_95 = EXCLUDED.precio_gasolina_95,
                estado_gasolina_95 = EXCLUDED.estado_gasolina_95;
        """)

        for _, fila in df_gasolineras.iterrows():
            conn.execute(
                upsert_sql,
                {
                    "fecha": fila["fecha_consulta"],
                    "id": fila["id_estacion"],
                    "marca": fila["marca"],
                    "muni": fila["municipio"],
                    "dir": fila["direccion"],
                    "hora": fila["horario"],
                    "abierto_24h": bool(fila["abierto_24h"]),
                    "gasoleo": None if pd.isna(fila["precio_gasoleo_a"]) else float(fila["precio_gasoleo_a"]),
                    "estado_gasoleo": fila["estado_gasoleo_a"],
                    "gasolina": None if pd.isna(fila["precio_gasolina_95"]) else float(fila["precio_gasolina_95"]),
                    "estado_gasolina": fila["estado_gasolina_95"],
                },
            )

        logging.info("Carga incremental completada en PostgreSQL.")
        mostrar_top_baratas(conn)


def mostrar_top_baratas(conn) -> None:
    hoy = date.today()
    for columna, etiqueta in [
        ("precio_gasolina_95", "GASOLINA 95"),
        ("precio_gasoleo_a", "GASÓLEO A"),
    ]:
        filas = conn.execute(
            text(f"""
                SELECT municipio, marca, direccion, {columna}
                FROM gasolineras_granada
                WHERE fecha_consulta = :hoy AND {columna} IS NOT NULL
                ORDER BY {columna} ASC
                LIMIT 5;
            """),
            {"hoy": hoy},
        ).fetchall()

        logging.info("--- TOP 5 MÁS BARATAS (%s) ---", etiqueta)
        for muni, marca, direccion, precio in filas:
            logging.info("  %s | %s (%s) -> %.3f €/L", muni, marca, direccion, precio)


if __name__ == "__main__":
    datos_brutos = descargar_datos()
    df_limpio = limpiar_datos(datos_brutos)
    guardar_en_postgres(df_limpio)


