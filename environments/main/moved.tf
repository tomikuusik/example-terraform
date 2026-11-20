# The root wiring moved into modules/stack. Needed by a state from before that change; delete
# once it is applied. Renames of project keys go to modules/stack/moved.tf.
moved {
  from = module.platform
  to   = module.stack.module.platform
}

moved {
  from = module.project_factory
  to   = module.stack.module.project_factory
}

moved {
  from = module.views
  to   = module.stack.module.views
}
