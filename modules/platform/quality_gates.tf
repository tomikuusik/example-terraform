resource "sonarqube_qualitygate" "this" {
  for_each = var.quality_gates

  name       = each.key
  is_default = each.value.is_default

  dynamic "condition" {
    for_each = each.value.conditions

    content {
      metric    = condition.key
      op        = condition.value.op
      threshold = condition.value.threshold
    }
  }
}
