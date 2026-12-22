locals {
  gate_exceptions = jsondecode(file("${path.module}/gate_exceptions.json"))
}
