# Data-only module: platform owners edit conventions.tf, instance.tf and alm.tf; the stack
# (modules/stack) applies them. Types and checks: modules/platform/variables.tf.
output "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern."
  value       = local.conventions
}

output "instance" {
  description = "Global settings, secured setting keys, new-code period."
  value       = local.instance
}

output "alm" {
  description = "GitHub integrations."
  value       = local.alm
}
