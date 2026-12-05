SELECT
    fecha,
    valor_tipo_cambio AS tasa_eur_dolar
FROM {{ source('datos_crudos', 'tipo_cambio_euro_dolar') }}
