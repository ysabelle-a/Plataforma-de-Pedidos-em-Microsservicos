"""
Serviço de Estoque - Loja Veloz
Responsável por reservar e dar baixa em itens de estoque.
Simula um serviço interno de inventário (dados em memória para fins de demonstração).
"""
import logging
import os
import time

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s estoque-service: %(message)s")
log = logging.getLogger(__name__)

SERVICE_NAME = "estoque-service"
VERSION = os.getenv("APP_VERSION", "1.0.0")

# "Banco" em memória apenas para demonstração do desafio.
ESTOQUE = {
    "sku-001": {"nome": "Tenis Runner", "quantidade": 50},
    "sku-002": {"nome": "Camiseta Dry Fit", "quantidade": 120},
    "sku-003": {"nome": "Garrafa Termica", "quantidade": 30},
}


@app.get("/healthz")
def healthz():
    """Liveness probe: processo está de pé."""
    return jsonify(status="ok", service=SERVICE_NAME, version=VERSION), 200


@app.get("/readyz")
def readyz():
    """Readiness probe: serviço pronto para receber tráfego."""
    return jsonify(status="ready", service=SERVICE_NAME), 200


@app.get("/estoque/<sku>")
def consultar(sku):
    item = ESTOQUE.get(sku)
    if not item:
        return jsonify(erro="sku não encontrado"), 404
    return jsonify(sku=sku, **item), 200


@app.post("/estoque/<sku>/reservar")
def reservar(sku):
    body = request.get_json(silent=True) or {}
    quantidade = int(body.get("quantidade", 1))

    item = ESTOQUE.get(sku)
    if not item:
        return jsonify(erro="sku não encontrado"), 404

    if item["quantidade"] < quantidade:
        log.warning("Estoque insuficiente para %s (pedido=%s, disponivel=%s)", sku, quantidade, item["quantidade"])
        return jsonify(erro="estoque insuficiente"), 409

    item["quantidade"] -= quantidade
    log.info("Reserva efetuada sku=%s quantidade=%s restante=%s", sku, quantidade, item["quantidade"])
    return jsonify(sku=sku, reservado=quantidade, restante=item["quantidade"]), 200


@app.get("/metrics")
def metrics():
    """Endpoint simplificado em formato Prometheus (exemplo didático)."""
    linhas = [
        "# HELP estoque_itens_total Quantidade total de itens por SKU",
        "# TYPE estoque_itens_total gauge",
    ]
    for sku, item in ESTOQUE.items():
        linhas.append(f'estoque_itens_total{{sku="{sku}"}} {item["quantidade"]}')
    return "\n".join(linhas), 200, {"Content-Type": "text/plain; version=0.0.4"}


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5003"))
    app.run(host="0.0.0.0", port=port)
