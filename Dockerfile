FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias de sistema y curl para los healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/

# Quality Gate CI/CD: aborta la compilación si las pruebas unitarias fallan
RUN python test_ipi_suite.py

EXPOSE 8000

CMD ["uvicorn", "ipi_msfctrl_api:app", "--host", "0.0.0.0", "--port", "8000"]
