module "payments" {
  source = "../../teams/payments/data"
}

locals {
  teams = {
    payments = module.payments.projects
  }
}
