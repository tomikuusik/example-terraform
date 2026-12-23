module "team" {
  source = "../../modules/team"

  name = basename(path.module)
  gate = sonarqube_qualitygate.shop

  projects = {
    "shop:cart" = { name = "Cart" }
    "shop:web"  = { name = "Web shop" }
  }
}

resource "sonarqube_qualitygate" "shop" {
  name = "Shop"

  condition {
    metric    = "new_violations"
    op        = "GT"
    threshold = "0"
  }
  condition {
    metric    = "new_coverage"
    op        = "LT"
    threshold = "70"
  }

  lifecycle {
    # Without its gate, a project that OpenTofu forgets would fall back to the default gate.
    destroy = false
  }
}
