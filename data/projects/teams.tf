module "payments" {
  source = "./payments"
}

locals {
  teams = {
    payments = module.payments.projects
  }
}
