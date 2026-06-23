FROM apache/airflow:2.9.0

USER root
RUN apt-get update && apt-get install -y gcc libpq-dev && rm -rf /var/lib/apt/lists/*

USER airflow
RUN pip install --no-cache-dir \
    dbt-duckdb==1.8.1 \
    duckdb \
    httpx==0.27.0 \
    plotly==5.22.0 \
    pandas==2.2.2 \
    reportlab==4.2.0 \
    faker==25.0.0 \
    psycopg2-binary
