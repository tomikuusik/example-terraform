variable "sonar_host" {
  type = string
}

variable "sonar_token" {
  type      = string
  sensitive = true
}

provider "sonarqube" {
  host  = var.sonar_host
  token = var.sonar_token
}
