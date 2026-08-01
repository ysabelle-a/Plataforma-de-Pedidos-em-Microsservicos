# ---- Stage 1: build de dependências ----
FROM python:3.12-slim AS builder

WORKDIR /app
COPY requirements.txt .
# Build wheels isolados para copiar só o necessário no estágio final (imagem final enxuta)
RUN pip install --no-cache-dir --upgrade pip \
    && pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# ---- Stage 2: imagem final, mínima e sem privilégios de root ----
FROM python:3.12-slim

WORKDIR /app

# Cria usuário não-root dedicado (boa prática de segurança em contêineres)
RUN addgroup --system app && adduser --system --ingroup app app

COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

COPY app.py .

USER app
EXPOSE 8080

# gunicorn em produção em vez do servidor de desenvolvimento do Flask
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--threads", "2", "--timeout", "30", "app:app"]
