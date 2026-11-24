# ① + ② + ③ for one environment: the platform data (platform/), the data files under data_dir, and the
# environment's options, resolved into what modules/stack creates. No resources: any source can replace it.
module "platform" {
  source = "../../platform"
}
