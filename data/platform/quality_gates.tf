locals {
  quality_gates = jsondecode(file("${path.module}/generated/quality_gates.json"))
}
