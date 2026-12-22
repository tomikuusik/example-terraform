locals {
  gate_exceptions = convert(jsondecode(file("${path.module}/gate_exceptions.json")), list(object({
    project = string
    gate    = string
    until   = string
    why     = string
  })))
}
