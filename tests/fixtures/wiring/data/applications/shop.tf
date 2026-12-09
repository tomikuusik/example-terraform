module "shop" {
  source   = "../../modules/application"
  key      = "shop"
  name     = "Shop"
  projects = [var.projects["acme:alpha-api"], var.projects["acme:beta-web"]]
}
