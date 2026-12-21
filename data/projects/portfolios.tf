locals {
  portfolios = jsondecode(file("${path.module}/generated/portfolios.json"))
}
