module "platform" {
  source = "../../platform"
}

# Every team waits for the whole platform: SonarQube copies the default permission template into a project when it creates it,
# and nothing in a project refers to the template.

module "identity" {
  source   = "../../teams/identity"
  platform = module.platform

  depends_on = [module.platform]
}

module "mobile" {
  source            = "../../teams/mobile"
  platform          = module.platform
  ci_webhook_secret = var.mobile_ci_webhook_secret

  depends_on = [module.platform]
}

module "payments" {
  source   = "../../teams/payments"
  platform = module.platform

  depends_on = [module.platform]
}

module "shop" {
  source = "../../teams/shop"

  depends_on = [module.platform]
}
