"""
Serviço de Pedidos - Loja Veloz
Cria e consulta pedidos. Orquestra chamadas síncronas a Estoque e Pagamentos
e publica o evento "PedidoCriado" (log estruturado simulando um tópico de mensageria).
Persiste os pedidos em PostgreSQL.
"""
import logging
import os
import time
import uuid

import psycopg2
import requests
from flask import Flask, jsonify, request
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s pedidos-service: %(message)s")
log = logging.getLogger(__name__)

SERVICE_NAME = "pedidos-service"
VERSION = os.getenv("APP_VERSION", "1.0.0")

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "pedidos_veloz")
DB_USER = os.getenv("DB_USER", "pedidos_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "changeme")

ESTOQUE_URL = os.getenv("ESTOQUE_URL", "http://estoque-service:5003")
PAGAMENTOS_URL = os.getenv("PAGAMENTOS_URL", "http://pagamentos-service:5002")


def get_conn(retries=10, delay=2):
    """Reconecta ao Postgres com retry — útil pois o Compose/K8s podem subir o DB depois da app."""
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            return psycopg2.connect(
                host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
            )
        except psycopg2.OperationalError as err:
            last_err = err
            log.warning("Postgres indisponível (tentativa %s/%s): %s", attempt, retries, err)
            time.sleep(delay)
    raise last_err


def init_db():
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS pedidos (
                id UUID PRIMARY KEY,
                sku VARCHAR(50) NOT NULL,
                quantidade INTEGER NOT NULL,
                valor NUMERIC(10, 2) NOT NULL,
                status VARCHAR(30) NOT NULL,
                transacao_id VARCHAR(100),
                criado_em TIMESTAMP NOT NULL DEFAULT NOW()
            );
            """
        )
    conn.close()

init_db()

@app.get("/healthz")
def healthz():
    return jsonify(status="ok", service=SERVICE_NAME, version=VERSION), 200


@app.get("/readyz")
def readyz():
    try:
        conn = get_conn(retries=1)
        conn.close()
        return jsonify(status="ready", service=SERVICE_NAME), 200
    except Exception:
        return jsonify(status="not-ready", service=SERVICE_NAME), 503


@app.post("/pedidos")
def criar_pedido():
    body = request.get_json(silent=True) or {}
    sku = body.get("sku")
    quantidade = int(body.get("quantidade", 1))
    valor = body.get("valor")

    if not sku or valor is None:
        return jsonify(erro="sku e valor são obrigatórios"), 400

    pedido_id = str(uuid.uuid4())
    log.info("evento=PedidoRecebido pedido_id=%s sku=%s quantidade=%s", pedido_id, sku, quantidade)

    # 1) Reserva de estoque (síncrono)
    try:
        resp_estoque = requests.post(
            f"{ESTOQUE_URL}/estoque/{sku}/reservar", json={"quantidade": quantidade}, timeout=3
        )
    except requests.RequestException as err:
        log.error("Falha ao contactar estoque-service: %s", err)
        return jsonify(erro="serviço de estoque indisponível"), 502

    if resp_estoque.status_code != 200:
        return jsonify(erro="falha na reserva de estoque", detalhe=resp_estoque.json()), 409

    # 2) Processamento de pagamento (síncrono)
    try:
        resp_pagamento = requests.post(
            f"{PAGAMENTOS_URL}/pagamentos", json={"pedido_id": pedido_id, "valor": valor}, timeout=5
        )
    except requests.RequestException as err:
        log.error("Falha ao contactar pagamentos-service: %s", err)
        return jsonify(erro="serviço de pagamentos indisponível"), 502

    if resp_pagamento.status_code != 201:
        status = "PAGAMENTO_RECUSADO"
        transacao_id = None
    else:
        status = "CONFIRMADO"
        transacao_id = resp_pagamento.json().get("transacao_id")

    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO pedidos (id, sku, quantidade, valor, status, transacao_id) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (pedido_id, sku, quantidade, valor, status, transacao_id),
        )
    conn.close()

    # 3) Publica evento de domínio (aqui simulado via log estruturado;
    #    em um cenário com fila real, isso seria um publish em um tópico "PedidoCriado")
    log.info(
        "evento=PedidoCriado pedido_id=%s status=%s transacao_id=%s", pedido_id, status, transacao_id
    )

    http_status = 201 if status == "CONFIRMADO" else 402
    return jsonify(
        id=pedido_id, sku=sku, quantidade=quantidade, valor=valor,
        status=status, transacao_id=transacao_id,
    ), http_status


@app.get("/pedidos/<pedido_id>")
def consultar_pedido(pedido_id):
    conn = get_conn()
    with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM pedidos WHERE id = %s", (pedido_id,))
        pedido = cur.fetchone()
    conn.close()

    if not pedido:
        return jsonify(erro="pedido não encontrado"), 404
    return jsonify(pedido), 200


@app.get("/pedidos")
def listar_pedidos():
    conn = get_conn()
    with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM pedidos ORDER BY criado_em DESC LIMIT 50")
        pedidos = cur.fetchall()
    conn.close()
    return jsonify(pedidos), 200


@app.get("/metrics")
def metrics():
    return (
        "# HELP pedidos_service_up Serviço de pedidos ativo\n"
        "# TYPE pedidos_service_up gauge\n"
        "pedidos_service_up 1\n",
        200,
        {"Content-Type": "text/plain; version=0.0.4"},
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5001"))
    app.run(host="0.0.0.0", port=port)
