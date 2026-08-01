"""
API Gateway - Loja Veloz
Ponto único de entrada HTTP. Roteia requisições para os microsserviços internos.
Em produção este papel também poderia ser feito por um Ingress Controller / Nginx,
mas manter um gateway de aplicação permite agregação de respostas e regras de borda
(rate limit, auth) centralizadas.
"""
import os

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

PEDIDOS_URL = os.getenv("PEDIDOS_URL", "http://pedidos-service:5001")
VERSION = os.getenv("APP_VERSION", "1.0.0")


@app.get("/healthz")
def healthz():
    return jsonify(status="ok", service="api-gateway", version=VERSION), 200


@app.get("/readyz")
def readyz():
    return jsonify(status="ready", service="api-gateway"), 200


@app.post("/api/pedidos")
def criar_pedido():
    resp = requests.post(f"{PEDIDOS_URL}/pedidos", json=request.get_json(silent=True), timeout=10)
    return jsonify(resp.json()), resp.status_code


@app.get("/api/pedidos/<pedido_id>")
def consultar_pedido(pedido_id):
    resp = requests.get(f"{PEDIDOS_URL}/pedidos/{pedido_id}", timeout=5)
    return jsonify(resp.json()), resp.status_code


@app.get("/api/pedidos")
def listar_pedidos():
    resp = requests.get(f"{PEDIDOS_URL}/pedidos", timeout=5)
    return jsonify(resp.json()), resp.status_code


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
