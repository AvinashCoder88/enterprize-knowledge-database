terraform {
  required_version = ">= 1.7"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Application = "enterprise-knowledge-assistant"
      Environment = "dev"
      ManagedBy   = "Terraform"
    }
  }
}

module "core" {
  source         = "../../modules/core"
  name           = "enterprise-knowledge-assistant"
  environment    = "dev"
  aws_region     = var.aws_region
  kendra_edition = var.kendra_edition
}
