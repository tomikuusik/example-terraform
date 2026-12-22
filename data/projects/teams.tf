module "cleanup" {
  source = "../../teams/cleanup/data"
}

module "unowned" {
  source = "../../teams/unowned/data"
}

locals {
  teams = {
    cleanup = module.cleanup.projects
    unowned = module.unowned.projects
  }
}
