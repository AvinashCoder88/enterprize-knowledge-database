variable "name" { type = string }
variable "environment" { type = string }
variable "aws_region" { type = string }
variable "kendra_edition" {
  type    = string
  default = "DEVELOPER_EDITION"
}
