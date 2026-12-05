WITH promedios_diarios AS (
    SELECT
        fecha,
        precio_brent_eur_litro,
        ROUND(AVG(precio_gasoleo_a), 3) AS precio_medio_gasoleo_a,
        ROUND(AVG(precio_gasolina_95), 3) AS precio_medio_gasolina_95
    FROM {{ ref('fct_carburantes_vs_brent') }}
    GROUP BY 
        fecha, 
        precio_brent_eur_litro
)

SELECT
    fecha,
    precio_brent_eur_litro,
    precio_medio_gasoleo_a,
    precio_medio_gasolina_95,
    ROUND(((precio_brent_eur_litro - LAG(precio_brent_eur_litro) OVER (ORDER BY fecha)) / NULLIF(LAG(precio_brent_eur_litro) OVER (ORDER BY fecha), 0)) * 100, 2) AS var_diaria_brent_pct,
    ROUND(((precio_medio_gasoleo_a - LAG(precio_medio_gasoleo_a) OVER (ORDER BY fecha)) / NULLIF(LAG(precio_medio_gasoleo_a) OVER (ORDER BY fecha), 0)) * 100, 2) AS var_diaria_gasoleo_pct,
    ROUND(((precio_medio_gasolina_95 - LAG(precio_medio_gasolina_95) OVER (ORDER BY fecha)) / NULLIF(LAG(precio_medio_gasolina_95) OVER (ORDER BY fecha), 0)) * 100, 2) AS var_diaria_gasolina_pct,
    ROUND(AVG(precio_brent_eur_litro) OVER (ORDER BY fecha ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 4) AS media_movil_7d_brent,
    ROUND(AVG(precio_medio_gasoleo_a) OVER (ORDER BY fecha ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 3) AS media_movil_7d_gasoleo_a,
    ROUND(AVG(precio_medio_gasolina_95) OVER (ORDER BY fecha ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 3) AS media_movil_7d_gasolina_95,
        -- Variación semanal del Brent frente a hace 7 días (%)
    ROUND(((precio_brent_eur_litro - LAG(precio_brent_eur_litro, 7) OVER (ORDER BY fecha)) / NULLIF(LAG(precio_brent_eur_litro, 7) OVER (ORDER BY fecha), 0)) * 100, 2) AS var_brent_hace_7d_pct
FROM promedios_diarios
ORDER BY fecha DESC
