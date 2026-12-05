WITH resumen_estaciones AS (
    SELECT
        id_estacion,
        marca,
        municipio,
        direccion,
        horario,
        abierto_24h,
        COUNT(*) AS dias_registrados,
        ROUND(AVG(precio_gasoleo_a), 3) AS precio_historico_medio_gasoleo_a,
        ROUND(AVG(precio_gasolina_95), 3) AS precio_historico_medio_gasolina_95
    FROM {{ ref('fct_carburantes_vs_brent') }}
    GROUP BY
        id_estacion,
        marca,
        municipio,
        direccion,
        horario,
        abierto_24h
)

SELECT
    id_estacion,
    marca,
    municipio,
    direccion,
    horario,
    abierto_24h,
    dias_registrados,
    precio_historico_medio_gasoleo_a,
    precio_historico_medio_gasolina_95,
    ROUND(precio_historico_medio_gasoleo_a - AVG(precio_historico_medio_gasoleo_a) OVER (PARTITION BY municipio), 3) AS diferencia_vs_media_municipio_gasoleo,
    ROUND(precio_historico_medio_gasolina_95 - AVG(precio_historico_medio_gasolina_95) OVER (PARTITION BY municipio), 3) AS diferencia_vs_media_municipio_gasolina,
    CASE 
        WHEN precio_historico_medio_gasoleo_a IS NOT NULL 
        THEN DENSE_RANK() OVER (PARTITION BY municipio ORDER BY precio_historico_medio_gasoleo_a ASC NULLS LAST)
    END AS ranking_en_municipio_gasoleo_a,
    CASE 
        WHEN precio_historico_medio_gasolina_95 IS NOT NULL 
        THEN DENSE_RANK() OVER (PARTITION BY municipio ORDER BY precio_historico_medio_gasolina_95 ASC NULLS LAST)
    END AS ranking_en_municipio_gasolina_95
FROM resumen_estaciones
