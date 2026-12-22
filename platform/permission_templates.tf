locals {
  permission_templates = jsondecode(file("${path.module}/generated/permission_templates.json"))
}
