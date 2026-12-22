locals {
  instance = jsondecode(file("${path.module}/generated/settings.json"))

  settings         = local.instance.settings
  secured_settings = local.instance.secured_settings
  new_code_period  = local.instance.new_code_period
}
