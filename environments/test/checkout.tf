# The project payments:checkout, built with the modules directly: data/ does not know it.

module "checkout_platform" {
  source = "../../modules/platform"

  quality_gates = {
    Checkout = {
      conditions = {
        new_violations = { op = "GT", threshold = "0" }
        new_coverage   = { op = "LT", threshold = "90" }
      }
    }
  }
}

module "checkout" {
  source = "../../modules/project"

  key        = "payments:checkout"
  name       = "Checkout"
  visibility = "public"
  tags       = ["module", "team-payments"]
  gate       = "Checkout"
  profiles   = { java = "Team Java" }

  depends_on = [module.checkout_platform, module.quality_profiles]
}
