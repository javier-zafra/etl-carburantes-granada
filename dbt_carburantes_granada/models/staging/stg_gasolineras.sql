SELECT
    fecha_consulta AS fecha,
    id_estacion,
    marca,
    municipio,
    direccion,
    horario,
    abierto_24h,
    precio_gasoleo_a,
    estado_gasoleo_a,
    precio_gasolina_95,
    estado_gasolina_95
FROM {{ source('datos_crudos', 'gasolineras_granada') }}
