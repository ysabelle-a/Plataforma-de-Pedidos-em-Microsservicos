# Infraestrutura como Código — Terraform

Esqueleto de IaC para provisionar o cluster EKS, VPC e banco RDS Postgres usado em
staging/produção. Não incluído no MVP de 4 semanas por completo (o cluster do MVP
pode ser um cluster gerenciado provisionado manualmente ou via um `terraform apply`
único), mas entregue aqui como ponto de partida documentado e reprodutível.

## Como usar

```bash
cd terraform
terraform init
terraform plan -var="environment=staging" -out=plan.tfplan
terraform apply plan.tfplan
```

## Por que Terraform (e não CloudFormation/Pulumi)
- Multi-cloud: caso a Loja Veloz avalie migrar de provedor no futuro, a curva de
  reaproveitamento de conhecimento é maior do que com ferramentas proprietárias de um
  único vendor (CloudFormation é AWS-only).
- Módulos públicos maduros (`terraform-aws-modules`) aceleram a criação de VPC/EKS/RDS
  seguindo boas práticas, sem reescrever tudo do zero.
- State remoto em S3 + lock via DynamoDB permite trabalho em equipe sem conflitos de
  infraestrutura aplicada por duas pessoas ao mesmo tempo.

## Estrutura
| Arquivo | Responsabilidade |
|---|---|
| `main.tf` | Recursos: VPC, cluster EKS, node group, RDS Postgres |
| `variables.tf` | Parâmetros configuráveis por ambiente (staging/production) |
| `outputs.tf` | Valores úteis pós-apply (endpoint do cluster, comando de kubeconfig) |

## Próximos passos (fora do escopo do MVP)
- Separar em módulos reutilizáveis (`modules/vpc`, `modules/eks`, `modules/rds`)
- Workspaces ou diretórios separados por ambiente (`envs/staging`, `envs/production`)
- Integrar `terraform plan` como etapa obrigatória no pipeline de CI/CD antes do apply
