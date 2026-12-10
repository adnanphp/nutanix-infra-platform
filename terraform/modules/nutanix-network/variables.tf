variable "cluster_ext_id" {
  type        = string
  description = "Cluster UUID (reserved for future subnet creation)"
}

variable "subnet_name" {
  type        = string
  description = "Name of existing subnet to look up"
}

variable "vlan_id" {
  type        = number
  default     = 0
  description = "Reserved for Phase 4 subnet creation"
}
