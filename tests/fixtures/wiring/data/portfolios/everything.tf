module "everything" {
  source         = "../../modules/portfolio"
  key            = "everything"
  name           = "Everything"
  selection_mode = "MANUAL"
  projects       = [var.projects["acme:beta-web"]]
  applications   = [var.applications["shop"]]
}
