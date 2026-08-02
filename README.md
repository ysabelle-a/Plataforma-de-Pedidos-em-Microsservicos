# Pedidos Veloz — Plataforma de Microsserviços (Loja Veloz)

Projeto — Cloud DevOps: Orchestrating Containers and Micro Services.

# Arquitetura

- API Gateway: ponto único de entrada HTTP, roteia para o serviço de Pedidos.
- Pedidos Service: orquestra a criação de pedidos, persiste em PostgreSQL, chama
  Estoque e Pagamentos e publica o evento `PedidoCriado`.
- Pagamentos Service: simula um gateway externo de pagamento.
- Estoque Service: reserva e dá baixa em itens.

