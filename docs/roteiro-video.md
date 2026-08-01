# Roteiro do Vídeo Pitch — Pedidos Veloz (até 4 minutos)

Dica de gravação: use OBS Studio (gratuito) para gravar tela + webcam/áudio. Grave o
terminal com fonte grande. Fale com calma — o roteiro abaixo cabe em ~4 minutos se você
não ler tudo literalmente, apenas usar como guia.

---

### 0:00 – 0:30 | Abertura e o problema (fala de câmera ou slide)
"Olá, meu nome é [SEU NOME] e vou apresentar a proposta de Cloud DevOps que desenvolvi
para a Loja Veloz, uma empresa de e-commerce que, nos últimos 12 meses, passou a sofrer
com três problemas recorrentes em produção: indisponibilidade durante deploys,
dificuldade de escalar em picos de acesso, e baixa rastreabilidade de falhas entre
serviços. O desafio era desenhar e implementar, em 4 semanas, uma solução ponta a ponta
que resolvesse esses três problemas antes de uma campanha promocional com pico de
tráfego previsto."

### 0:30 – 1:15 | Visão geral da arquitetura (mostrar o diagrama do README)
"A plataforma 'Pedidos Veloz' é composta por quatro serviços: um API Gateway como porta
de entrada, o serviço de Pedidos, que orquestra a criação de um pedido, o serviço de
Pagamentos, que simula a integração com um gateway externo, e o serviço de Estoque, que
controla reservas. Um banco PostgreSQL persiste os pedidos. Optei por comunicação HTTP
síncrona entre eles no MVP, porque o cliente precisa de confirmação imediata do pedido
— e já deixo o evento 'PedidoCriado' registrado em log estruturado, preparando uma
futura migração para mensageria assíncrona sem reescrever o fluxo principal."

### 1:15 – 1:45 | Demonstração do ambiente local (tela: terminal)
"No ambiente de desenvolvimento, todo o time sobe a aplicação completa com um único
comando do Docker Compose."
```bash
docker compose up --build
```
"Aqui vemos os cinco containers subindo: Postgres e os quatro serviços."
[Mostrar `docker compose ps` com tudo healthy]
"E consigo testar o fluxo completo de criação de um pedido direto pelo Gateway:"
```bash
curl -X POST http://localhost:8080/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{"sku": "sku-001", "quantidade": 2, "valor": 259.90}'
```
[Mostrar resposta JSON com status "CONFIRMADO"]

### 1:45 – 2:15 | Conteinerização (tela: Dockerfile)
"Cada serviço tem um Dockerfile multi-stage: um estágio de build gera as dependências, e
o estágio final usa uma imagem Python slim, roda com usuário não-root e usa gunicorn
como servidor de produção — nada de servidor de desenvolvimento em produção. As imagens
são versionadas pelo hash do commit no pipeline de CI/CD, nunca só pela tag latest."

### 2:15 – 2:50 | Kubernetes (tela: k8s/base/*.yaml)
"Em produção, a aplicação roda em Kubernetes. Aqui no Deployment do API Gateway, uso
Rolling Update com maxUnavailable zero — ou seja, a capacidade nunca cai durante um
deploy, atacando diretamente o problema de indisponibilidade relatado pela empresa.
Também configurei HPA baseado em CPU e memória para escalar automaticamente nos picos
de tráfego, ConfigMaps e Secrets para separar configuração de credenciais, e
NetworkPolicies que bloqueiam por padrão qualquer comunicação entre serviços que eu não
tenha liberado explicitamente."
[Mostrar rapidamente `kubectl get hpa -n pedidos-veloz` e `kubectl get pods -n pedidos-veloz`]

### 2:50 – 3:20 | CI/CD (tela: .github/workflows/ci-cd.yaml)
"O pipeline no GitHub Actions roda lint e testes em toda Pull Request, faz o scan de
vulnerabilidades das imagens com Trivy, publica as imagens no registry, faz deploy
automático em staging, e só chega em produção depois de uma aprovação manual — importante
porque este sistema lida com pagamentos."

### 3:20 – 3:50 | Observabilidade (tela: README de observability)
"Para resolver a baixa rastreabilidade de falhas, cada serviço expõe métricas no formato
Prometheus, os logs são estruturados em stdout, e configurei um OpenTelemetry Collector
que encaminha traces para o Jaeger — assim, quando um pedido falha, dá para ver
exatamente em qual serviço, no meio da cadeia Gateway → Pedidos → Estoque/Pagamentos, o
problema aconteceu. Avaliei usar um service mesh como Istio, mas para 4 serviços em um
MVP de 4 semanas, o ganho não compensava a complexidade operacional adicional."

### 3:50 – 4:00 | Encerramento
"Essa é a proposta: do ambiente local padronizado até produção observável e escalável,
com deploys seguros. Toda a documentação e o passo a passo de execução estão no README
do repositório. Obrigado!"

---

## Checklist antes de gravar
- [ ] Ambiente local rodando (`docker compose up --build`) e testado
- [ ] Terminal com fonte grande (18pt+) e tema de alto contraste
- [ ] README e diagrama de arquitetura abertos em uma aba
- [ ] Arquivos-chave abertos em abas: docker-compose.yml, um Dockerfile, k8s/base/api-gateway.yaml, .github/workflows/ci-cd.yaml, observability/README.md
- [ ] Testar áudio antes de gravar a versão final
- [ ] Publicar no YouTube como "não listado" e copiar o link para o README.md e para o PDF da parte prática
