# A gate of a team's own. It cannot be the default of the instance: that one is in platform/.
resource "sonarqube_qualitygate" "this" {
  name = var.name

  dynamic "condition" {
    for_each = var.conditions

    content {
      metric    = condition.key
      op        = condition.value.op
      threshold = condition.value.threshold
    }
  }

  lifecycle {
    # Without its gate, a project that OpenTofu forgets would fall back to the default gate.
    destroy = false
  }
}
