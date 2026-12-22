# One module call per project folder teams/<team>/<project>, and its key in team_projects.

locals {
  team_projects = [module.payments_checkout.key]
}

module "payments_checkout" {
  source = "../../teams/payments/checkout"

  depends_on = [module.quality_profiles]
}
