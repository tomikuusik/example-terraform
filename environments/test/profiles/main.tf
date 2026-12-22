module "platform_data" {
  source = "../../../data/platform"
}

locals {
  quality_profiles = module.platform_data.quality_profiles
}

module "quality_profiles" {
  source = "../../../modules/quality_profiles"

  quality_profiles = local.quality_profiles
}
