import os
import pulumi
import pulumi_gcp as gcp

project = "host-native-deploy"
region = "asia-south1"
zone = "asia-south1-a"

ssh_pub_path = os.path.expanduser("~/.ssh/id_ed25519.pub")
with open(ssh_pub_path, "r") as f:
    ssh_pub_key = f.read().strip()

network = gcp.compute.get_network(name="default", project=project)

# Firewall: External mTLS edge on 6001 + SSH
fw_edge = gcp.compute.Firewall(
    "s02-allow-edge",
    project=project,
    network=network.id,
    allows=[gcp.compute.FirewallAllowArgs(protocol="tcp", ports=["6001"])],
    source_ranges=["0.0.0.0/0"],
    target_tags=["s02-edge"],
)

# Firewall: Internal VPC traffic between edge -> app -> db
fw_internal = gcp.compute.Firewall(
    "s02-allow-internal",
    project=project,
    network=network.id,
    allows=[
        gcp.compute.FirewallAllowArgs(protocol="tcp", ports=["6002", "6003", "5432"])
    ],
    source_tags=["s02-edge", "s02-app", "s02-db"],
    target_tags=["s02-edge", "s02-app", "s02-db"],
)

def make_node(name: str, tags: list[str]) -> gcp.compute.Instance:
    return gcp.compute.Instance(
        name,
        project=project,
        zone=zone,
        machine_type="e2-micro",
        tags=tags,
        boot_disk=gcp.compute.InstanceBootDiskArgs(
            initialize_params=gcp.compute.InstanceBootDiskInitializeParamsArgs(
                image="ubuntu-os-cloud/ubuntu-2404-lts-amd64",
                size=10,
            )
        ),
        network_interfaces=[
            gcp.compute.InstanceNetworkInterfaceArgs(
                network=network.id,
                access_configs=[gcp.compute.InstanceNetworkInterfaceAccessConfigArgs()],
            )
        ],
        metadata={"ssh-keys": f"ubuntu:{ssh_pub_key}"},
    )

edge = make_node("s02-node1-edge", ["s02-edge"])
app = make_node("s02-node2-app", ["s02-app"])
db = make_node("s02-node3-db", ["s02-db"])

pulumi.export("edge_public_ip", edge.network_interfaces[0].access_configs[0].nat_ip)
pulumi.export("app_public_ip", app.network_interfaces[0].access_configs[0].nat_ip)
pulumi.export("app_private_ip", app.network_interfaces[0].network_ip)
pulumi.export("db_public_ip", db.network_interfaces[0].access_configs[0].nat_ip)
pulumi.export("db_private_ip", db.network_interfaces[0].network_ip)