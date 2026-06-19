import boto3
import argparse

# AMI IDs for ap-south-1 (Mumbai)
AMI_MAP = {
    "ubuntu": "ami-0f58b397bc5c1f2e8",
    "amazon-linux": "ami-0f918f7e67a3323f0"
}

def get_args():
    parser = argparse.ArgumentParser(description="EC2 Automation Tool")

    parser.add_argument("--os", required=True, choices=["ubuntu", "amazon-linux"])
    parser.add_argument("--type", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--region", default="ap-south-1")

    return parser.parse_args()


def create_instance(args):
    print("\n=== EC2 Provisioning Tool ===\n")

    os_choice = args.os
    instance_type = args.type
    instance_name = args.name
    key_name = args.key
    region = args.region

    if os_choice not in AMI_MAP:
        print("Invalid OS selected.")
        return

    ec2 = boto3.resource(
        "ec2",
        region_name=region
    )

    print("\nCreating EC2 Instance...\n")

    instances = ec2.create_instances(
        ImageId=AMI_MAP[os_choice],
        InstanceType=instance_type,
        KeyName=key_name,
        MinCount=1,
        MaxCount=1,
        TagSpecifications=[
            {
                "ResourceType": "instance",
                "Tags": [
                    {
                        "Key": "Name",
                        "Value": instance_name
                    }
                ]
            }
        ]
    )

    instance = instances[0]

    print("Waiting for instance to enter running state...")

    instance.wait_until_running()
    instance.reload()

    print("\n===== EC2 CREATED SUCCESSFULLY =====")
    print("Instance ID :", instance.id)
    print("Public IP   :", instance.public_ip_address)
    print("State       :", instance.state['Name'])
    print("SSH         : ssh -i {}.pem ubuntu@{}".format(key_name, instance.public_ip_address))
    print("====================================")


if __name__ == "__main__":
    args = get_args()
    create_instance(args)