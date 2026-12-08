resource "sonarqube_qualitygate" "this" {
  name       = var.name
  is_default = var.is_default

  dynamic "condition" {
    for_each = var.conditions
    content {
      metric    = condition.value.metric
      op        = condition.value.op
      threshold = condition.value.threshold
    }
  }
}
