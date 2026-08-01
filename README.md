# Pedidos Veloz — Plataforma de Microsserviços (Loja Veloz)

Projeto acadêmico UniFECAF — Cloud DevOps: Orchestrating Containers and Micro Services.

Entrega contínua de uma plataforma de pedidos em microsserviços: do Docker Compose ao
Kubernetes com observabilidade e CI/CD.

> 🎥 **Vídeo pitch:** substitua este link pelo link do YouTube (não listado) — ver `docs/roteiro-video.md`.

## Arquitetura

```
                    ┌──────────────┐
   Cliente  ───────▶│ API Gateway  │
                    └──────┬───────┘
                           │
                    ┌──────▼────────┐
                    │ Pedidos       │──────────┐
                    │ Service       │           │
                    └──────┬────────┘           │
              ┌────────────┼──────────────┐     │
              ▼                           ▼     ▼
      ┌───────────────┐          ┌────────────────┐   ┌────────────┐
      │ Estoque       │          │ Pagamentos      │   │ PostgreSQL │
      │ Service       │          │ Service         │   │            │
      └───────────────┘          └────────────────┘   └────────────┘
```

- **API Gateway**: ponto único de entrada HTTP, roteia para o serviço de Pedidos.
- **Pedidos Service**: orquestra a criação de pedidos, persiste em PostgreSQL, chama
  Estoque e Pagamentos de forma síncrona e publica o evento `PedidoCriado` (log
  estruturado — ver justificativa de mensageria abaixo).
- **Pagamentos Service**: simula um gateway externo de pagamento.
- **Estoque Service**: reserva e dá baixa em itens.

### Por que sem fila de mensagens (mensageria) no MVP?
O desafio trata a mensageria como opcional. Optamos por chamadas HTTP síncronas entre
Pedidos → Estoque/Pagamentos porque, para o MVP de 4 semanas, o fluxo de criação de
pedido precisa de **confirmação imediata** (o cliente só recebe "pedido confirmado"
depois que o pagamento é aprovado). Introduzir uma fila (RabbitMQ/Kafka) agregaria
complexidade operacional sem resolver um problema real do escopo atual. O evento
`PedidoCriado` já é emitido como log estruturado, preparando o terreno para migrar
para eventos assíncronos reais (ex.: notificar um serviço de e-mail) sem reescrever o
fluxo principal.

## 1. Ambiente local (Docker Compose)

Pré-requisitos: Docker e Docker Compose instalados.

```bash
cp .env.example .env
docker compose up --build
```

Isso sobe: Postgres, estoque-service, pagamentos-service, pedidos-service e o
api-gateway, todos na rede interna `pedidos-net`. Apenas o Gateway (porta 8080) e o
Postgres (porta 5432, para debug local) ficam expostos ao host.

### Testando o fluxo completo
```bash
curl -X POST http://localhost:8080/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{"sku": "sku-001", "quantidade": 2, "valor": 259.90}'

curl http://localhost:8080/api/pedidos
```

Para derrubar o ambiente: `docker compose down -v` (o `-v` remove o volume do Postgres).

## 2. Conteinerização e versionamento de imagens

Cada serviço tem um `Dockerfile` multi-stage:
1. **Stage builder**: instala dependências e gera wheels.
2. **Stage final**: imagem `python:3.12-slim` enxuta, sem ferramentas de build, rodando
   com usuário não-root (`app`), expondo apenas a porta necessária, com `gunicorn` como
   servidor WSGI de produção (em vez do servidor de desenvolvimento do Flask).

Versionamento de imagens: cada build no CI/CD gera duas tags — o **SHA do commit**
(imutável, rastreável) e `latest` (conveniência). Recomenda-se **nunca** fazer deploy em
produção usando a tag `latest`; use sempre o SHA para saber exatamente qual código está
rodando.

```bash
docker build -t pedidos-veloz/pedidos-service:$(git rev-parse --short HEAD) ./pedidos-service
```

## 3. Kubernetes — Produção mínima

Manifests em `k8s/base/`, organizados com Kustomize.

```bash
# 1) Cria o Secret com as credenciais reais (NUNCA versionar isso em texto claro)
kubectl create secret generic pedidos-veloz-secrets \
  --namespace=pedidos-veloz \
  --from-literal=DB_USER=pedidos_user \
  --from-literal=DB_PASSWORD='<sua-senha-forte>' \
  --dry-run=client -o yaml | kubectl apply -f -

# 2) Aplica todo o restante (namespace, configmap, deployments, services, hpa, netpol)
kubectl apply -k k8s/base

# 3) Acompanha o rollout
kubectl get pods -n pedidos-veloz -w
kubectl rollout status deployment/api-gateway -n pedidos-veloz
```

O que está incluso:
- **Deployments + Services** para os 4 serviços de aplicação e **StatefulSet** para o
  Postgres (identidade de rede estável + PVC dedicado).
- **ConfigMap** para configuração não-sensível e **Secret** para credenciais.
- **Readiness/Liveness probes** em todos os serviços de aplicação.
- **HPA** (Horizontal Pod Autoscaler) baseado em CPU/memória — ver justificativa em
  `k8s/base/hpa.yaml`.
- **NetworkPolicy** com "default deny" + liberação explícita apenas dos fluxos
  necessários (Gateway → Pedidos → Estoque/Pagamentos/Postgres).
- **PodDisruptionBudget** garantindo disponibilidade mínima durante manutenções.
- **Pod Security Standards** (`restricted`) a nível de namespace + `securityContext`
  (usuário não-root, sem escalonamento de privilégio, `readOnlyRootFilesystem`,
  todas as capabilities dropadas) em cada container.
- **Ingress** (nginx) expondo o api-gateway externamente com TLS gerenciável via
  cert-manager (não incluso no MVP).

### Estratégia de deploy: Rolling Update
Optamos por **Rolling Update** (não Blue-Green nem Canary) para o MVP porque:
- É nativo do Kubernetes (`Deployment.spec.strategy`), sem infraestrutura adicional.
- Com `maxUnavailable: 0` e `maxSurge: 1`, a capacidade nunca cai durante o deploy —
  atende diretamente à dor relatada pela Loja Veloz ("indisponibilidades durante
  deploys").
- Blue-Green exigiria manter dois ambientes completos simultaneamente (custo maior) e
  Canary exigiria uma malha de tráfego (service mesh) ou Ingress com suporte a split de
  tráfego — ambos desproporcionais ao prazo de 4 semanas. Ficam registrados como
  evolução natural pós-MVP, especialmente Canary para o `pedidos-service`, que concentra
  a lógica de negócio mais crítica.

## 4. CI/CD

Pipeline completo em `.github/workflows/ci-cd.yaml`, com os estágios:
1. **Lint & testes** (flake8 + pytest) por serviço, em toda PR.
2. **Scan de vulnerabilidades** da imagem com Trivy.
3. **Build & push** das imagens para o GitHub Container Registry (tag = SHA do commit).
4. **Deploy em staging**, automático após merge na `main`.
5. **Deploy em produção**, com **gate de aprovação manual** via GitHub Environments
   (`environment: production` + required reviewers configurados nas Settings do repo).

Segredos do pipeline (`KUBE_CONFIG_STAGING`, `KUBE_CONFIG_PROD`) ficam armazenados como
GitHub Actions Secrets, nunca no código.

## 5. Observabilidade

Ver detalhes em `observability/README.md`. Resumo:
- **Métricas**: endpoint `/metrics` (Prometheus) em cada serviço.
- **Logs**: logs estruturados em stdout, prontos para coleta por Fluent Bit/Loki.
- **Tracing distribuído**: configuração de exemplo do OpenTelemetry Collector
  encaminhando spans para Jaeger, permitindo ver o caminho completo de uma requisição
  entre os 4 serviços.
- **Service Mesh**: avaliado e **não adotado no MVP** — justificativa no README de
  observabilidade.

## 6. Infraestrutura como Código (Terraform)

Esqueleto em `terraform/` provisionando VPC, cluster EKS gerenciado e RDS Postgres,
com state remoto em S3 + lock em DynamoDB. Ver `terraform/README.md`.

## Estrutura do repositório

```
pedidos-veloz/
├── api-gateway/            # Dockerfile + app.py
├── pedidos-service/        # Dockerfile + app.py (Postgres)
├── pagamentos-service/     # Dockerfile + app.py
├── estoque-service/        # Dockerfile + app.py
├── docker-compose.yml
├── .env.example
├── k8s/base/                # manifests Kubernetes + kustomization.yaml
├── .github/workflows/       # pipeline CI/CD
├── observability/           # OpenTelemetry Collector + Prometheus
├── terraform/                # IaC (VPC, EKS, RDS)
└── docs/                     # relatórios e roteiro do vídeo
```

## Autoria
Trabalho desenvolvido para a disciplina de Cloud DevOps (UniFECAF).
