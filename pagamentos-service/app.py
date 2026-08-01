"""
Serviço de Pagamentos - Loja Veloz
Simula a integração com um gateway de pagamento externo (ex.: Stripe/PagSeguro).
Em produção, aqui entraria a chamada HTTP real ao provedor, com retries e circuit breaker.
"""
import logging
import os
import random
import time
import uuid

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s pagamentos-service: %(message)s")
log = logging.getLogger(__name__)

SERVICE_NAME = "pagamentos-service"
VERSION = os.getenv("APP_VERSION", "1.0.0")
# Simula latência/instabilidade de um provedor externo real
FALHA_SIMULADA_PCT = float(os.getenv("FALHA_SIMULADA_PCT", "0.05"))


@app.get("/healthz")
def healthz():
    return jsonify(status="ok", service=SERVICE_NAME, version=VERSION), 200


@app.get("/readyz")
def readyz():
    return jsonify(status="ready", service=SERVICE_NAME), 200


@app.post("/pagamentos")
def processar_pagamento():
    body = request.get_json(silent=True) or {}
    valor = body.get("valor")
    pedido_id = body.get("pedido_id")

    if valor is None or pedido_id is None:
        return jsonify(erro="valor e pedido_id são obrigatórios"), 400

    # Simula tempo de rede até o provedor externo
    time.sleep(random.uniform(0.05, 0.2))

    if random.random() < FALHA_SIMULADA_PCT:
        log.error("Falha simulada no processamento do pagamento pedido_id=%s", pedido_id)
        return jsonify(erro="gateway de pagamento indisponível"), 502

    transacao_id = str(uuid.uuid4())
    log.info("Pagamento aprovado pedido_id=%s valor=%s transacao_id=%s", pedido_id, valor, transacao_id)
    return jsonify(
        status="aprovado",
        pedido_id=pedido_id,
        valor=valor,
        transacao_id=transacao_id,
    ), 201


@app.get("/metrics")
def metrics():
    return (
        "# HELP pagamentos_service_up Serviço de pagamentos ativo\n"
        "# TYPE pagamentos_service_up gauge\n"
        "pagamentos_service_up 1\n",
        200,
        {"Content-Type": "text/plain; version=0.0.4"},
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5002"))
    app.run(host="0.0.0.0", port=port)
