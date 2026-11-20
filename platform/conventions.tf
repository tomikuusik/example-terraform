# Skeleton - replaced by the bootstrap. Literal values only (tools/schemas.py reads this file).
locals {
  conventions = {
    # name => project permissions (admin, codeviewer, issueadmin, scan, securityhotspotadmin, user)
    permission_sets = {}
    # group => permission set: on every project (unless excluded) and in the default template
    standard_groups = {}
    standard_tags   = []
    # project_key_pattern = "^\\S+$"   # regexp every project key must match
  }
}
