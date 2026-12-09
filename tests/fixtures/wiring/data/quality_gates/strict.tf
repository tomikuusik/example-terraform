module "strict" {
  source = "../../modules/gate"
  name   = "Strict"
  conditions = {
    new_coverage = { op = "LT", threshold = "80" }
  }
}
