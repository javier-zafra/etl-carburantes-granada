SELECT
    g.fecha,
    g.id_estacion,
    g.marca,
    g.municipio,
    g.direccion,
    g.horario,
    g.abierto_24h,
    g.precio_gasoleo_a,
    g.estado_gasoleo_a,
    g.precio_gasolina_95,
    g.estado_gasolina_95,
    b.precio_brent_dolares,
    c.tasa_eur_dolar,
    ROUND((b.precio_brent_dolares / NULLIF(c.tasa_eur_dolar, 0)) / 158.987, 4) AS precio_brent_eur_litro
FROM {{ ref('stg_gasolineras') }} AS g
LEFT JOIN {{ ref('stg_brent') }} AS b
    ON g.fecha = b.fecha
LEFT JOIN {{ ref('stg_cambio_eur_dolar') }} AS c
    ON g.fecha = c.fecha
