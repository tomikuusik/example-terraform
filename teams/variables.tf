variable "managed" {
  type        = set(string)
  description = "The teams that the environment manages; null: every team. An application or portfolio that lists a project of another team is held back too."
  default     = null
}
