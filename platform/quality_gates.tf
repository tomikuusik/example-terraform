resource "sonarqube_qualitygate" "standard" {
  name       = "Standard"
  is_default = true

  condition {
    metric    = "new_violations"
    op        = "GT"
    threshold = "0"
  }
  condition {
    metric    = "new_coverage"
    op        = "LT"
    threshold = "80"
  }
}

resource "sonarqube_qualitygate" "strict" {
  name = "Strict"

  condition {
    metric    = "new_violations"
    op        = "GT"
    threshold = "0"
  }
  condition {
    metric    = "new_coverage"
    op        = "LT"
    threshold = "90"
  }
}
