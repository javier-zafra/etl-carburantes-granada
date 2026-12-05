FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY etl_gasolineras_granada.py .
COPY etl_cotizacion_brent_diaria.py .
COPY etl_cambio_eur_dolar.py .
CMD ["python", "-u", "etl_cambio_eur_dolar.py"]