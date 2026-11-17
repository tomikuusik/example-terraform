# Escape hatch: things the factory does not model live in custom_*.tf next to it.
# Always reference the factory output (not the literal key) so OpenTofu orders
# the webhook after the project and fails loudly if the project disappears.
resource "sonarqube_webhook" "pay_checkout_deploy" {
  name    = "deploy-gate"
  url     = "https://ci.acme.example/hooks/sonarqube"
  project = module.project_factory.projects["PAY:checkout"]
}
