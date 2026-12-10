output "subnet_ext_id" {
  value       = local.subnet_ext_id
  description = "UUID of the existing subnet"
}

output "subnet_count" {
  value       = local.subnet_count
  description = "Number of subnets matching the name (should be 1)"
}
