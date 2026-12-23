output "quality_gates" {
  description = "The shared quality gates."
  value = {
    standard = sonarqube_qualitygate.standard
    strict   = sonarqube_qualitygate.strict
  }
}

output "quality_profiles" {
  description = "The shared quality profiles."
  value = {
    company_java = module.company_java
  }
}
