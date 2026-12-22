module "cleanup" {
  source = "../../teams/cleanup/data"
}

module "payments" {
  source = "../../teams/payments/data"
}

module "unowned" {
  source = "../../teams/unowned/data"
}

locals {
  teams = {
    cleanup  = module.cleanup.projects
    payments = module.payments.projects
    unowned  = module.unowned.projects
  }
}
