variable "prism_endpoint" {
  type        = string
  description = "Prism Central IP or FQDN"
}

variable "prism_port" {
  type        = number
  default     = 9440
  description = "Prism Central API port"
}

variable "prism_api_key" {
  type        = string
  sensitive   = true
  description = "Nutanix service-account API key (pc.2024.3+)"
}

variable "prism_insecure" {
  type        = bool
  default     = true
  description = "Skip TLS verification (lab only)"
}

variable "cluster_ext_id" {
  type        = string
  description = "Nutanix cluster UUID where the VM will be created"
}

variable "subnet_name" {
  type        = string
  description = "Existing subnet name to use (must already exist in Prism)"
}

variable "vlan_id" {
  type        = number
  default     = 0
  description = "VLAN ID (0 = untagged). Only used if creating a subnet."
}

variable "vm_name" {
  type        = string
  default     = "demo-vm-phase2"
  description = "Name of the VM to provision"
}

variable "memory_size_mib" {
  type        = number
  default     = 2048
  description = "VM memory in MiB (converted to bytes internally)"
}

variable "num_sockets" {
  type        = number
  default     = 1
}

variable "num_cores_per_socket" {
  type        = number
  default     = 2
}

variable "disk_size_gib" {
  type        = number
  default     = 20
  description = "Boot disk size in GiB"
}
