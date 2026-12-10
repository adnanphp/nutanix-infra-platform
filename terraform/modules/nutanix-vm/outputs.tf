output "vm_ext_id" {
  value       = nutanix_virtual_machine_v2.this.ext_id
  description = "UUID of the created VM"
}

output "vm_name" {
  value       = nutanix_virtual_machine_v2.this.name
  description = "Name of the created VM"
}
