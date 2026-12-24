package main

import (
	"github.com/pulumi/pulumi-gcp/sdk/v10/go/gcp/compute"
	"github.com/pulumi/pulumi/sdk/v3/go/pulumi"
)

func main() {
	pulumi.Run(func(ctx *pulumi.Context) error {
		// 1. Custom VPC network
		network, err := compute.NewNetwork(ctx, "hybrid-lab-vpc", &compute.NetworkArgs{
			AutoCreateSubnetworks: pulumi.Bool(false),
		})
		if err != nil {
			return err
		}

		// 2. Subnet in asia-south1 (Mumbai)
		subnet, err := compute.NewSubnetwork(ctx, "hybrid-lab-subnet", &compute.SubnetworkArgs{
			Network:     network.ID(),
			IpCidrRange: pulumi.String("10.10.0.0/24"),
			Region:      pulumi.String("asia-south1"),
		})
		if err != nil {
			return err
		}

		// 3. Firewall: allow SSH (22) and Nginx mTLS edge (443) only
		_, err = compute.NewFirewall(ctx, "hybrid-lab-allow-ssh-https", &compute.FirewallArgs{
			Network: network.ID(),
			Allows: compute.FirewallAllowArray{
				&compute.FirewallAllowArgs{
					Protocol: pulumi.String("tcp"),
					Ports:    pulumi.StringArray{pulumi.String("22"), pulumi.String("443")},
				},
			},
			SourceRanges: pulumi.StringArray{pulumi.String("0.0.0.0/0")},
			TargetTags:   pulumi.StringArray{pulumi.String("objstore-edge")},
		})
		if err != nil {
			return err
		}

		// 4. GCP Spot VM (Debian 12, x86_64)
		instance, err := compute.NewInstance(ctx, "objstore-spot-01", &compute.InstanceArgs{
			MachineType: pulumi.String("e2-small"),
			Zone:        pulumi.String("asia-south1-a"),
			Tags:        pulumi.StringArray{pulumi.String("objstore-edge")},
			BootDisk: &compute.InstanceBootDiskArgs{
				InitializeParams: &compute.InstanceBootDiskInitializeParamsArgs{
					Image: pulumi.String("debian-cloud/debian-12"),
					Size:  pulumi.Int(20),
				},
			},
			NetworkInterfaces: compute.InstanceNetworkInterfaceArray{
				&compute.InstanceNetworkInterfaceArgs{
					Subnetwork: subnet.ID(),
					AccessConfigs: compute.InstanceNetworkInterfaceAccessConfigArray{
						&compute.InstanceNetworkInterfaceAccessConfigArgs{}, // Ephemeral public IP
					},
				},
			},
			Scheduling: &compute.InstanceSchedulingArgs{
				ProvisioningModel:         pulumi.String("SPOT"),
				Preemptible:               pulumi.Bool(true),
				AutomaticRestart:          pulumi.Bool(false),
				OnHostMaintenance:         pulumi.String("TERMINATE"),
				InstanceTerminationAction: pulumi.String("STOP"),
			},
		})
		if err != nil {
			return err
		}

		// Export the external IP for Ansible
		ctx.Export("vm_name", instance.Name)
		ctx.Export("vm_ip", instance.NetworkInterfaces.Index(pulumi.Int(0)).AccessConfigs().Index(pulumi.Int(0)).NatIp())

		return nil
	})
}