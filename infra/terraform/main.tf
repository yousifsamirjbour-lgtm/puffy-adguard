terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# Strictly $0 cost: read-only data sources referencing the EXISTING Free Tier EC2 instance
data "aws_instance" "existing_free_tier" {
  instance_id = var.existing_ec2_instance_id
}

data "aws_security_group" "existing_sg" {
  id = var.existing_security_group_id
}
