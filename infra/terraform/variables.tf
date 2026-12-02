variable "aws_region" {
  type        = string
  description = "AWS region of the existing Free Tier EC2 instance"
  default     = "eu-north-1"
}

variable "existing_ec2_instance_id" {
  type        = string
  description = "Existing AWS Free Tier EC2 instance ID (reused at $0 incremental cost)"
  default     = "i-02ebb767c08c8d155"
}

variable "existing_security_group_id" {
  type        = string
  description = "Existing Security Group ID attached to the Free Tier EC2 instance"
  default     = "sg-037265bd60b3c1ca3"
}

variable "domain_name" {
  type        = string
  description = "DuckDNS target domain"
  default     = "puffyai.duckdns.org"
}

variable "app_port" {
  type        = number
  description = "Local Docker port proxied by Nginx"
  default     = 8091
}
