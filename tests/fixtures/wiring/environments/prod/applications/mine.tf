module "mine" {
  source   = "../../../modules/application"
  key      = "mine"
  name     = "Mine"
  projects = [var.projects["acme:alpha-api"], var.projects["acme:legacy"]]
}
