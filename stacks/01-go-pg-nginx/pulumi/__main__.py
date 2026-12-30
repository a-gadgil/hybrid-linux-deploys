import os
import pulumi
import pulumi_gcp as gcp

config = pulumi.Config()
my_ip_cidr = config.get("my_ip_cidr") or "0.0.0.0/0"
region = config.get("region") or "asia-south1"
zone = config.get("zone") or "asia-south1-a"
ssh_user = config.get("ssh_user") or "ubuntu"

ssh_pub_key_path = os.path.expanduser(config.get("ssh_pub_key_path") or "~/.ssh/id_ed25519.pub")
with open(ssh_pub_key_path, "r", encoding="utf-8") as f:
    ssh_pub_key = f.read().strip()

# Network
vpc = gcp.compute.Network("s01-vpc", auto_create_subnetworks=False)
subnet = gcp.compute.Subnetwork(
    "s01-subnet",
    ip_cidr_range="10.10.1.0/24",
    region=region,
    network=vpc.id,
)

# Firewall Rules (least privilege tier-to-tier)
gcp.compute.Firewall(
    "s01-allow-ssh",
    network=vpc.id,
    allows=[gcp.compute.FirewallAllowArgs(protocol="tcp", ports=["22"])],
    source_ranges=[my_ip_cidr],
    target_tags=["s01-node"],
)

gcp.compute.Firewall(
    "s01-allow-edge-mtls",
    network=vpc.id,
    allows=[gcp.compute.FirewallAllowArgs(protocol="tcp", ports=["8443"])],
    source_ranges=[my_ip_cidr],
    target_tags=["s01-edge"],
)

gcp.compute.Firewall(
    "s01-allow-edge-to-app",
    network=vpc.id,
    allows=[gcp.compute.FirewallAllowArgs(protocol="tcp", ports=["8080"])],
    source_tags=["s01-edge"],
    target_tags=["s01-app"],
)

gcp.compute.Firewall(
    "s01-allow-app-to-db",
    network=vpc.id,
    allows=[gcp.compute.FirewallAllowArgs(protocol="tcp", ports=["5432"])],
    source_tags=["s01-app"],
    target_tags=["s01-db"],
)

def make_node(name, role_tag):
    return gcp.compute.Instance(
        name,
        machine_type="e2-micro",
        zone=zone,
        tags=["s01-node", role_tag],
        boot_disk=gcp.compute.InstanceBootDiskArgs(
            initialize_params=gcp.compute.InstanceBootDiskInitializeParamsArgs(
                image="ubuntu-os-cloud/ubuntu-2404-lts-amd64",
                size=15,
            )
        ),
        network_interfaces=[
            gcp.compute.InstanceNetworkInterfaceArgs(
                subnetwork=subnet.id,
                access_configs=[gcp.compute.InstanceNetworkInterfaceAccessConfigArgs()],
            )
        ],
        metadata={
            "ssh-keys": f"{ssh_user}:{ssh_pub_key}",
        },
    )

edge = make_node("s01-node1-edge", "s01-edge")
app = make_node("s01-node2-app", "s01-app")
db = make_node("s01-node3-db", "s01-db")

pulumi.export("edge_public_ip", edge.network_interfaces[0].access_configs[0].nat_ip)
pulumi.export("app_public_ip", app.network_interfaces[0].access_configs[0].nat_ip)
pulumi.export("app_private_ip", app.network_interfaces[0].network_ip)
pulumi.export("db_public_ip", db.network_interfaces[0].access_configs[0].nat_ip)
pulumi.export("db_private_ip", db.network_interfaces[0].network_ip)
