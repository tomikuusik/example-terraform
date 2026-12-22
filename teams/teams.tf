module "cleanup" {
  source = "./cleanup/data"
}

module "unowned" {
  source = "./unowned/data"
}

locals {
  teams = {
    cleanup = module.cleanup.projects
    unowned = module.unowned.projects
  }
}
