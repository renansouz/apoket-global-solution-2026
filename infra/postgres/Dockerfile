# APOKET | PostgreSQL 17 + PostGIS 3 (arm64 e amd64)
# A imagem oficial postgis/postgis não publica arm64, por isso
# partimos da imagem oficial do Postgres e instalamos o PostGIS via apt.
FROM postgres:17

RUN apt-get update \
  && apt-get install -y --no-install-recommends postgresql-17-postgis-3 \
  && rm -rf /var/lib/apt/lists/*