# Observabilidade — Pedidos Veloz

Este projeto adota os **três pilares da observabilidade**: métricas, logs e tracing distribuído.

## 1. Métricas
Cada serviço expõe `/metrics` em formato Prometheus (ver `app.py` de cada serviço).
O Prometheus (`prometheus.yml`) faz *service discovery* automático dos Pods no
namespace `pedidos-veloz` via Kubernetes SD. As métricas alimentam dashboards no
**Grafana** (não incluído no MVP, mas plugável apontando um datasource Prometheus).

Métricas recomendadas para os dashboards de produção:
- Taxa de erros HTTP (4xx/5xx) por serviço
- Latência p50/p95/p99 por rota
- Réplicas ativas vs. HPA `desiredReplicas`
- Reservas de estoque rejeitadas por falta de saldo (métrica de negócio)

## 2. Logs
Todos os serviços emitem **logs estruturados em stdout/stderr** (nunca em arquivo local),
seguindo o princípio de "logs como stream" do 12-Factor App. Em Kubernetes, isso permite
que qualquer agente (Fluent Bit, Vector, Loki) colete os logs do runtime do container
sem que a aplicação precise saber onde eles serão armazenados.

Pipeline recomendado: **Fluent Bit (DaemonSet) → Loki → Grafana**.

## 3. Tracing distribuído
O `otel-collector-config.yaml` mostra como um OpenTelemetry Collector centraliza spans
vindos de cada serviço e os encaminha ao Jaeger. Isso é essencial no cenário da Loja Veloz:
quando um pedido falha, o time precisa ver em um único trace se o gargalo foi o
estoque, o pagamento ou o próprio banco — hoje isso não é possível.

Instrumentação necessária em cada serviço (próximo passo além do MVP):
```bash
pip install opentelemetry-distro opentelemetry-exporter-otlp
opentelemetry-bootstrap -a install
```
E então rodar cada serviço com:
```bash
opentelemetry-instrument --traces_exporter otlp --exporter_otlp_endpoint http://otel-collector:4317 gunicorn app:app
```

## 4. Service Mesh (opcional, justificativa)
Para o MVP de 4 semanas, **não recomendamos Istio** — a curva de aprendizado e a
sobrecarga operacional (sidecars, control plane) não se justificam para 4 microsserviços.
Tracing e mTLS básico são obtidos de forma mais simples via OpenTelemetry (acima) e
NetworkPolicies (`k8s/base/network-policy.yaml`). Uma service mesh (Istio ou Linkerd)
passa a valer a pena se o número de serviços crescer significativamente ou se houver
exigência de mTLS automático entre todos os serviços sem alterar código de aplicação.
