variable "sonarqube_token" {
  type        = string
  description = "A token of an administrator of the instance, from TF_VAR_sonarqube_token."
  sensitive   = true
  ephemeral   = true
}
