import boto3

REGION = "ap-south-1"

# --------------------------------
# AWS CONNECTION
# --------------------------------
ec2_client = boto3.client(
    "ec2",
    region_name=REGION
)

ec2_resource = boto3.resource(
    "ec2",
    region_name=REGION
)

def get_os_options():

    os_list = []

    # Ubuntu (Canonical)
    ubuntu = ec2_client.describe_images(
        Owners=['099720109477'],
        Filters=[
            {
                'Name': 'name',
                'Values': [
                    'ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*'
                ]
            },
            {
                'Name': 'state',
                'Values': ['available']
            }
        ]
    )

    latest_ubuntu = sorted(
        ubuntu['Images'],
        key=lambda x: x['CreationDate'],
        reverse=True
    )[0]

    os_list.append({
        "name": "Ubuntu 22.04 LTS",
        "ami": latest_ubuntu['ImageId'],
        "user": "ubuntu"
    })

    # Amazon Linux
    amazon = ec2_client.describe_images(
        Owners=['137112412989'],
        Filters=[
            {
                'Name': 'name',
                'Values': ['al2023-ami-*']
            }
        ]
    )

    latest_amazon = sorted(
        amazon['Images'],
        key=lambda x: x['CreationDate'],
        reverse=True
    )[0]

    os_list.append({
        "name": "Amazon Linux 2023",
        "ami": latest_amazon['ImageId'],
        "user": "ec2-user"
    })

    # Rocky Linux
    rocky = ec2_client.describe_images(
        Owners=['679593333241'],
        Filters=[
            {
                'Name': 'name',
                'Values': ['Rocky-*']
            }
        ]
    )

    if rocky['Images']:

        latest_rocky = sorted(
            rocky['Images'],
            key=lambda x: x['CreationDate'],
            reverse=True
        )[0]

        os_list.append({
            "name": "Rocky Linux",
            "ami": latest_rocky['ImageId'],
            "user": "rocky"
        })

    return os_list
# --------------------------------
# INSTANCE TYPES
# --------------------------------
def get_instance_types():

    paginator = ec2_client.get_paginator(
        'describe_instance_types'
    )

    instance_types = []

    for page in paginator.paginate():

        instance_types.extend(
            page['InstanceTypes']
        )

    instance_types = sorted(
        instance_types,
        key=lambda x: x['InstanceType']
    )

    return instance_types

# --------------------------------
# KEY PAIRS
# --------------------------------
def get_key_pairs():

    response = ec2_client.describe_key_pairs()

    return response['KeyPairs']


# --------------------------------
# SECURITY GROUPS
# --------------------------------
def get_security_groups(vpc_id):

    response = ec2_client.describe_security_groups(
        Filters=[
            {
                'Name': 'vpc-id',
                'Values': [vpc_id]
            }
        ]
    )

    return response['SecurityGroups']

# ------------------------------
# INBOUND RULES
# ------------------------------
def configure_inbound_rules(sg_id):
    print("\nInbound Rules")

    print("Open SSH (22)?")
    ssh = input("y/n: ").lower()

    print("Open HTTP (80)?")
    http = input("y/n: ").lower()

    print("Open HTTPS (443)?")
    https = input("y/n: ").lower()
    permissions = []
    if ssh == "y":
        permissions.append(
            {
                "IpProtocol": "tcp",
                "FromPort": 22,
                "ToPort": 22,
                "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "SSH Access"}],
            }
        )

    if http == "y":
        permissions.append(
            {
                "IpProtocol": "tcp",
                "FromPort": 80,
                "ToPort": 80,
                "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "HTTP Access"}],
            }
        )

    if https == "y":
        permissions.append(
            {
                "IpProtocol": "tcp",
                "FromPort": 443,
                "ToPort": 443,
                "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "HTTPS Access"}],
            }
        )

    if permissions:

        try:

            ec2_client.authorize_security_group_ingress(
                GroupId=sg_id, IpPermissions=permissions
            )

            print("Inbound rules updated.")

        except Exception as e:

            if "InvalidPermission.Duplicate" in str(e):
                print("Rule already exists.")
            else:
                print(e)


# ------------------------------
# SUBNET
# ------------------------------
def get_subnets(vpc_id):


        subnet_response = ec2_client.describe_subnets(
            Filters=[


                {
                    'Name': 'vpc-id',
                    'Values': [vpc_id]
                
                }
            ]
        )
        
        route_tables = ec2_client.describe_route_tables(
            Filters=[
                {
                    'Name': 'vpc-id',
                    'Values': [vpc_id]
                }
            
            ]
        )
        subnets = []

        for subnet in subnet_response['Subnets']:
            subnet_id = subnet['SubnetId']
            az = subnet['AvailabilityZone']

            subnet_type = "Private"


        
            for rt in route_tables['RouteTables']:

                associated = False

                for assoc in rt.get('Associations', []):

                    if assoc.get('SubnetId') == subnet_id:
                        associated = True
                        break

                if associated:

                    for route in rt.get('Routes', []):

                        gateway = route.get(
                            'GatewayId',
                            ''
                        )

                        if gateway.startswith('igw-'):
                            subnet_type = "Public"

            subnets.append({
                "SubnetId": subnet_id,
                "AZ": az,
                "Type": subnet_type
            })

        return subnets


# --------------------------------
# MENU HELPER
# --------------------------------
def menu_select(options, title, display_key):

    print(f"\n{title}")

    for i, item in enumerate(options, 1):

        if isinstance(display_key, list):

            text = " | ".join(
                str(item[k]) for k in display_key
            )

        else:
            text = item[display_key]

        print(f"{i}. {text}")

    choice = int(input("\nChoose option: "))

    return options[choice - 1]


# --------------------------------
# MAIN
# --------------------------------
def main():

    print("\n===== EC2 Dynamic Launcher =====")

    # ------------------------------
    # OS SELECTION
    # ------------------------------
    os_options = get_os_options()

    selected_os = menu_select(
        os_options,
        "Available Operating Systems",
        "name"
    )

    ami_id = selected_os['ami']
    ssh_user = selected_os['user']
    os_name = selected_os['name']

    # ------------------------------
    # INSTANCE TYPES
    # ------------------------------
    instance_types = get_instance_types()

    selected_type = menu_select(
        instance_types,
        "Available Instance Types",
        "InstanceType"
    )

    instance_type = selected_type['InstanceType']

    # ------------------------------
    # VPC
    # ------------------------------
    vpc_id = "vpc-017fe6d302c5ffbf9"

    # ------------------------------
    # SUBNETS
    # ------------------------------
    subnets = get_subnets(vpc_id)
    selected_subnet = menu_select(
        subnets,
        "Available Subnets",
        ["SubnetId", "AZ", "Type"]
    
    )
    subnet_id = selected_subnet['SubnetId']

    # ------------------------------
    # AUTO ASSIGN PUBLIC IP
    # ------------------------------
    print("\nAuto Assign Public IP")
    print("1. Yes")
    print("2. No")

    ip_choice = input("\nChoose option: ")

    associate_public_ip = (
        True if ip_choice == "1"
        else False
    )

    # ------------------------------
    # KEY PAIRS
    # ------------------------------
    keys = get_key_pairs()

    if not keys:
        print("No key pairs found.")
        return

    selected_key = menu_select(
        keys,
        "Available Key Pairs",
        "KeyName"
    )

    key_name = selected_key['KeyName']

    # ------------------------------
    # SECURITY GROUPS
    # ------------------------------
    sgs = get_security_groups(vpc_id)

    selected_sg = menu_select(
        sgs,
        "Available Security Groups",
        ["GroupName", "GroupId"]
    )

    sg_id = selected_sg['GroupId']

    # ------------------------------
    # INBOUND RULE
    # ------------------------------
    configure_inbound_rules(sg_id)

    # ------------------------------
    # INSTANCE NAME
    # ------------------------------
    instance_name = input(
        "\nEnter instance name: "
    )

    # ------------------------------
    # CREATE INSTANCE
    # ------------------------------
    print("\nCreating EC2 instance...")

    instances = ec2_resource.create_instances(
        ImageId=ami_id,
        InstanceType=instance_type,
        KeyName=key_name,
        NetworkInterfaces=[
            {
                'SubnetId': subnet_id,
                'DeviceIndex': 0,
                'AssociatePublicIpAddress': 
                associate_public_ip,
                'Groups': [sg_id]
            }
        ],
        MinCount=1,
        MaxCount=1,
        TagSpecifications=[
            {
                'ResourceType': 'instance',
                'Tags': [
                    {
                        'Key': 'Name',
                        'Value': instance_name
                    }
                ]
            }
        ]
    )

    instance = instances[0]

    print(
        "\nWaiting for instance to enter running state..."
    )

    instance.wait_until_running()
    instance.reload()

    # ------------------------------
    # OUTPUT
    # ------------------------------
    print("\n===== INSTANCE CREATED =====")

    print("OS          :", os_name)
    print("Instance ID :", instance.id)
    print("Public IP   :", instance.public_ip_address)
    print("State       :", instance.state['Name'])
    print("Key Pair    :", key_name)
    print("Security GP :", sg_id)

    print("\nSSH Command:")

    print(
        f"ssh -i {key_name}.pem "
        f"{ssh_user}@{instance.public_ip_address}"
    )

    print("\n==============================")


# --------------------------------
# RUN
# --------------------------------
if __name__ == "__main__":
    main()
