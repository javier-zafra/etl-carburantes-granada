SELECT
    fecha,
    precio_brent_dolares
FROM {{ source('datos_crudos', 'brent') }}
