output "all" {
  description = "Application key => key of the created application."
  value = {
    shop = module.shop.key
  }
}
