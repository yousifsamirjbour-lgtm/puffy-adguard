output "ec2_public_ip" {
  description = "Public IP of existing AWS Free Tier EC2 (point puffyai.duckdns.org here)"
  value       = data.aws_instance.existing_free_tier.public_ip
}

output "instance_id" {
  value = data.aws_instance.existing_free_tier.id
}

output "instance_type" {
  value = data.aws_instance.existing_free_tier.instance_type
}

output "security_group_id" {
  value = data.aws_security_group.existing_sg.id
}

output "domain" {
  value = var.domain_name
}

output "app_port" {
  value = var.app_port
}

output "incremental_monthly_cost" {
  description = "Cost audit verification"
  value       = "$0 (reuses existing Free Tier EC2 instance)"
}
