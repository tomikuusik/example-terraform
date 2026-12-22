output "ancestors" {
  description = "The value that applies the rules again when it changes."
  value       = terraform_data.ancestors.input
}
