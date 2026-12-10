terraform {
  required_version = ">= 1.5.0"
  required_providers {
    nutanix = {
      source  = "nutanix/nutanix"
      version = ">= 2.5.1"
    }
  }
}

# Provider configured via environment variables:
#   NUTANIX_ENDPOINT  (Prism Central IP or FQDN)
#   NUTANIX_API_KEY   (service-account API key, Prism Central 2024.3+)
#   NUTANIX_PORT      (default 9440)
# Never commit credentials. Use terraform.tfvars (gitignored) or env vars.

provider "nutanix" {
  endpoint = var.prism_endpoint
  port     = var.prism_port
  api_key  = var.prism_api_key
  insecure = var.prism_insecure
}

module "network" {
  source = "../../modules/nutanix-network"

  cluster_ext_id = var.cluster_ext_id
  subnet_name    = var.subnet_name
  vlan_id        = var.vlan_id
}

module "vm" {
  source = "../../modules/nutanix-vm"

  vm_name              = var.vm_name
  cluster_ext_id       = var.cluster_ext_id
  subnet_ext_id        = module.network.subnet_ext_id
  memory_size_mib      = var.memory_size_mib
  num_sockets          = var.num_sockets
  num_cores_per_socket = var.num_cores_per_socket
  disk_size_gib        = var.disk_size_gib
}

output "vm_ext_id" {
  value       = module.vm.vm_ext_id
  description = "UUID of the provisioned VM"
}

output "vm_name" {
  value       = module.vm.vm_name
  description = "Name of the provisioned VM"
}

output "subnet_ext_id" {
  value       = module.network.subnet_ext_id
  description = "UUID of the subnet used by the VM"
}
