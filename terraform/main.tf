# Esqueleto de IaC para provisionar a infraestrutura da Loja Veloz na AWS (EKS).
# Escolhido um provider gerenciado (EKS) em vez de cluster próprio (kubeadm em VMs)
# porque reduz o esforço operacional de manter o control plane, o que é essencial
# dado o prazo curto de 4 semanas do MVP e o tamanho da equipe de operações.
#
# Este arquivo é um ESQUELETO: os módulos referenciados (terraform-aws-modules) são
# públicos e amplamente usados em produção, mas os valores (CIDR, tamanhos de instância,
# tags) devem ser ajustados à realidade da empresa antes do apply.

terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Backend remoto: o state NUNCA deve ficar local em um projeto de equipe —
  # perder o arquivo .tfstate local significa perder o rastreamento de toda a infra.
  backend "s3" {
    bucket         = "pedidos-veloz-terraform-state"   # ajustar por ambiente
    key            = "eks/terraform.tfstate"
    region         = "sa-east-1"
    dynamodb_table = "pedidos-veloz-terraform-locks"   # lock table evita apply concorrente
    encrypt        = true
  }
}

provider "aws" {
  region = var.aws_region
}

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"

  name = "${var.project_name}-vpc"
  cidr = var.vpc_cidr

  azs             = var.availability_zones
  private_subnets = var.private_subnet_cidrs
  public_subnets  = var.public_subnet_cidrs

  enable_nat_gateway = true
  single_nat_gateway = var.environment != "production"  # 1 NAT em staging (custo), 1 por AZ em prod

  tags = local.common_tags
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = "${var.project_name}-${var.environment}"
  cluster_version = "1.29"

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    default = {
      min_size       = var.node_min_size
      max_size       = var.node_max_size
      desired_size   = var.node_desired_size
      instance_types = [var.node_instance_type]
      capacity_type  = "ON_DEMAND"
    }
  }

  # Cluster Autoscaler complementa o HPA: HPA escala Pods, o Cluster Autoscaler
  # escala os NÓS quando não há mais capacidade para agendar novos Pods.
  cluster_endpoint_public_access = true

  tags = local.common_tags
}

# Banco de dados gerenciado (RDS) — alternativa recomendada ao Postgres em StatefulSet
# para o ambiente de PRODUÇÃO, já que gerenciar backup/failover de banco dentro do
# próprio cluster aumenta o risco operacional. Em dev/staging, o StatefulSet do
# k8s/base/postgres.yaml é suficiente e mais barato.
module "rds_postgres" {
  source  = "terraform-aws-modules/rds/aws"
  version = "~> 6.0"

  identifier = "${var.project_name}-${var.environment}"

  engine         = "postgres"
  engine_version = "16"
  instance_class = var.db_instance_class

  allocated_storage     = 20
  max_allocated_storage = 100

  db_name  = "pedidos_veloz"
  username = "pedidos_user"
  port     = 5432

  multi_az               = var.environment == "production"
  backup_retention_period = 7

  vpc_security_group_ids = [module.vpc.default_security_group_id]
  subnet_ids              = module.vpc.private_subnets

  tags = local.common_tags
}

locals {
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}
