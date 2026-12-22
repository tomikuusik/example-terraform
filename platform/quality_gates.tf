locals {
  quality_gates = {
    Standard = {
      conditions = {
        new_violations = { op = "GT", threshold = "0" }
      }
    }

    Strict = {
      conditions = {
        new_violations               = { op = "GT", threshold = "0" }
        new_coverage                 = { op = "LT", threshold = "80" }
        new_duplicated_lines_density = { op = "GT", threshold = "3" }
      }
    }
  }
}
