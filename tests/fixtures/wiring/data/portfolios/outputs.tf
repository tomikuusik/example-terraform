output "all" {
  description = "Portfolio key => key of the created portfolio."
  value = {
    everything = module.everything.key
  }
}
