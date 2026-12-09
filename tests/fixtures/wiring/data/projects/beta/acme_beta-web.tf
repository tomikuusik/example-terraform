module "acme_beta_web" {
  source       = "../../../modules/project"
  key          = "acme:beta-web"
  name         = "Beta Web"
  conventions  = var.conventions
  quality_gate = var.gates.strict.name
  tags         = ["web"]
}
