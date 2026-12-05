SELECT 
    fecha,
    municipio,
    COUNT(*) AS total_estaciones,
    SUM(CASE WHEN abierto_24h THEN 1 ELSE 0 END) AS total_abierto_24,
    ROUND(AVG(precio_gasoleo_a), 3) AS precio_medio_gasoleo_a,
    MIN(precio_gasoleo_a) AS precio_min_gasoleo_a,
    MAX(precio_gasoleo_a) AS precio_max_gasoleo_a,
    ROUND((MAX(precio_gasoleo_a) - MIN(precio_gasoleo_a)) * 50, 2) AS ahorro_deposito_50l_gasoleo_a,
    ROUND(AVG(precio_gasolina_95), 3) AS precio_medio_gasolina_95,
    MIN(precio_gasolina_95) AS precio_min_gasolina_95,
    MAX(precio_gasolina_95) AS precio_max_gasolina_95,
    ROUND((MAX(precio_gasolina_95) - MIN(precio_gasolina_95)) * 50, 2) AS ahorro_deposito_50l_gasolina_95,
    precio_brent_eur_litro
FROM {{ ref('fct_carburantes_vs_brent') }}
GROUP BY 
    fecha, 
    municipio, 
    precio_brent_eur_litro
