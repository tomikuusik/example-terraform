resource "sonarqube_alm_github" "this" {
  for_each = var.github_integrations

  key            = each.key
  url            = each.value.url
  app_id         = each.value.app_id
  client_id      = each.value.client_id
  client_secret  = var.github_secrets[each.key].client_secret
  private_key    = var.github_secrets[each.key].private_key
  webhook_secret = var.github_secrets[each.key].webhook_secret

  lifecycle {
    precondition {
      condition     = contains(keys(var.github_secrets), each.key)
      error_message = "No secrets for the GitHub integration ${each.key}: set them in github_secrets (TF_VAR_github_secrets)."
    }
  }
}
