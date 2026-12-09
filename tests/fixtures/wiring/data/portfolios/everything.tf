module "everything" {
  source         = "../../modules/portfolio"
  key            = "everything"
  name           = "Everything"
  selection_mode = "MANUAL"
  projects       = [var.projects["acme:beta-web"], var.projects["acme:legacy"]]
  applications   = [var.applications["shop"]]
}
