variable "conventions" {
  type        = any
  description = "module.platform.conventions: what every project follows."
}

variable "gates" {
  type        = any
  description = "module.gates.all: gate module name => gate (name)."
}

variable "profiles" {
  type        = any
  description = "module.profiles.all: profile module name => profile (name)."
}
