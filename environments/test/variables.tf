variable "mobile_ci_webhook_secret" {
  type        = string
  description = "The secret of the webhook CI of the team mobile, from TF_VAR_mobile_ci_webhook_secret."
  sensitive   = true
}

variable "sonarqube_token" {
  type        = string
  description = "A token of an administrator of the instance, from TF_VAR_sonarqube_token."
  sensitive   = true
  ephemeral   = true
}
