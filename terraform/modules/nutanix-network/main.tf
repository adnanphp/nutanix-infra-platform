# Phase 2 uses an EXISTING subnet via data source.
# Creating subnets is Phase 4 (hybrid cloud) territory.
# This keeps Phase 2 safe to run against a lab without mutating network config.

data "nutanix_subnets_v2" "this" {
  filter = "name eq '${var.subnet_name}'"
}

locals {
  subnet_ext_id = try(data.nutanix_subnets_v2.this.subnets[0].ext_id, null)
  subnet_count  = length(try(data.nutanix_subnets_v2.this.subnets, []))
}
