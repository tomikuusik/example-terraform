module "cleanup" {
  source = "./cleanup/data"
}

module "payments" {
  source = "./payments/data"
}

module "unowned" {
  source = "./unowned/data"
}

locals {
  teams = {
    cleanup  = module.cleanup.projects
    payments = module.payments.projects
    unowned  = module.unowned.projects
  }
}
