# Uses the v2 resource — required for forward compatibility.
# Legacy nutanix_virtual_machine (v1) is on the deprecation path.

resource "nutanix_virtual_machine_v2" "this" {
  name        = var.vm_name
  description = "Managed by Terraform — phase 2"

  # v2 API expects memory_size_bytes, not MiB
  memory_size_bytes = var.memory_size_mib * 1024 * 1024

  num_sockets          = var.num_sockets
  num_cores_per_socket = var.num_cores_per_socket

  # Cluster reference (v2 uses list of cluster references)
  clusters = [{
    ext_id = var.cluster_ext_id
  }]

  # NIC attached to the provided subnet
  nics = [{
    network_info = {
      subnet = {
        ext_id = var.subnet_ext_id
      }
    }
  }]

  # Boot disk
  disks = [{
    disk_size_bytes = var.disk_size_gib * 1024 * 1024 * 1024
  }]
}
