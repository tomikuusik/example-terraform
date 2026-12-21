locals {
  applications = jsondecode(file("${path.module}/generated/applications.json"))
}
