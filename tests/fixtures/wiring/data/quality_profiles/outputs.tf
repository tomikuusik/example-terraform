output "all" {
  description = "Profile module name => profile (name)."
  value = {
    java_base       = module.java_base
    java_foo_xx_yyy = module.java_foo_xx_yyy
  }
}
