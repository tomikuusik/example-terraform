locals {
  quality_profiles = jsondecode(file("${path.module}/generated/quality_profiles.json"))
}
