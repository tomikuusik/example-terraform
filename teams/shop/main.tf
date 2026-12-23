module "gate" {
  source = "../../modules/quality_gate"

  name = "Shop"
  conditions = {
    new_violations = { op = "GT", threshold = 0 }
    new_coverage   = { op = "LT", threshold = 70 }
  }
}

module "team" {
  source = "../../modules/team"

  name = basename(path.module)
  gate = module.gate

  projects = {
    "shop:cart" = { name = "Cart" }
    "shop:web"  = { name = "Web shop" }
  }
}
