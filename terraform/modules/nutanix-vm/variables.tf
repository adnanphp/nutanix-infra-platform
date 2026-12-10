variable "vm_name" {
  type        = string
  description = "VM name (max 80 chars)"
}

variable "cluster_ext_id" {
  type        = string
  description = "Nutanix cluster UUID"
}

variable "subnet_ext_id" {
  type        = string
  description = "Subnet UUID from the network module"
}

variable "memory_size_mib" {
  type        = number
  default     = 2048
  description = "Memory in MiB — converted to bytes for v2 API"
}

variable "num_sockets" {
  type    = number
  default = 1
}

variable "num_cores_per_socket" {
  type    = number
  default = 2
}

variable "disk_size_gib" {
  type    = number
  default = 20
}
