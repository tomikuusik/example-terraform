output "all" {
  description = "Application key => key of the created application."
  value = {
    mine = module.mine.key
  }
}
