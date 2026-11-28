import argparse
import csv
import ipaddress
from pathlib import Path

#last two digits of my student id
X = 7

#turn the ipv4 address into one number for calculations
def ip_to_int(address):
    parts = address.split(".")
    if len(parts) != 4:
        raise ValueError("Enter a valid IP address")
    number = 0
    for part in parts:
        if not part.isascii() or not part.isdigit():
            raise ValueError("IPv4 sections must be a value from 0 to 255")
        if len(part) > 1 and part.startswith("0"):
            raise ValueError("Remove leading zeroes from IPv4 groups")
        octet = int(part)
        if not 0 <= octet <= 255:
            raise ValueError("IPv4 groups must be from 0 to 255.")
        #multiply by 256 to make room for the next address part
        number = number * 256 + octet
    return number

#turn the stored number back into an ipv4 address
def int_to_ip(number):
    if not 0 <= number < 2**32:
        raise ValueError("IPv4 numbers must fit in 32 bits")
    parts = []
    for position in range(4):
        part = number % 256
        parts.insert(0, str(part))
        number = number // 256
    return ".".join(parts)

def read_prefix(prefix):
    prefix = int(str(prefix).lstrip("/"))
    if not 0 <= prefix <= 32:
        raise ValueError("An IPv4 prefix must be between /0 and /32")
    return prefix

#separate private and public addresses from other special addresses
def address_scope(address):
    number = ip_to_int(address)
    for first, last in (("10.0.0.0", "10.255.255.255"),
                        ("172.16.0.0", "172.31.255.255"),
                        ("192.168.0.0", "192.168.255.255")):
        if ip_to_int(first) <= number <= ip_to_int(last):
            return "private (RFC 1918)"
    if ipaddress.IPv4Address(address).is_global:
        return "public/global"
    return "special-use / non-public"

#calculate the network address host range and other subnet details
def subnet_info(cidr):
    address, prefix_text = cidr.split("/")
    prefix = read_prefix(prefix_text)
    number = ip_to_int(address)

    #use the host bits to calculate the block size and mask
    size = 2 ** (32 - prefix)
    mask = 2**32 - size

    #clear the host bits to find the network address
    network = number & mask
    broadcast = network + size - 1

    #prefixes of 31 and 32 keep all their addresses usable
    if prefix >= 31:
        first, last, usable = network, broadcast, size
    else:
        first, last, usable = network + 1, broadcast - 1, size - 2

    return {"address": address, "prefix": prefix, "network": int_to_ip(network),
            "broadcast": int_to_ip(broadcast), "first_host": int_to_ip(first),
            "last_host": int_to_ip(last), "usable_hosts": usable,
            "mask": int_to_ip(mask), "block_size": size,
            "scope": address_scope(address)}

#show each address part as eight binary digits
def binary_ip(address):
    parts = []
    for part in address.split("."):
        parts.append(format(int(part), "08b"))
    return ".".join(parts)

#show how the ip and mask produce the network address
def print_and(address, prefix):
    info = subnet_info(f"{address}/{read_prefix(prefix)}")
    print(f"IP       {binary_ip(address)}  {address}")
    print(f"Mask     {binary_ip(info['mask'])}  {info['mask']}")
    print(f"AND      {binary_ip(info['network'])}  {info['network']}")

def same_subnet(first, second, prefix):
    prefix = read_prefix(prefix)
    a = subnet_info(f"{first}/{prefix}")
    b = subnet_info(f"{second}/{prefix}")
    return a["network"] == b["network"]

#calculate the required hosts using the assignment formulas
def company_departments(x):
    if not 0 <= x <= 99:
        raise ValueError("X must be the last two ID digits, from 0 to 99.")
    return [("Engineering", 120 + x), ("Sales", 60 + x),
            ("HR", 25 + x % 10), ("Servers", 10 + x % 7),
            ("Router link 1", 2), ("Router link 2", 2), ("Router link 3", 2)]

def host_count(group):
    return group[1]

#assign the smallest fitting subnets to the largest groups first
def vlsm_plan(block, departments):
    parent = subnet_info(block)
    next_address = ip_to_int(parent["network"])
    if ip_to_int(parent["address"]) != next_address:
        raise ValueError("The parent block must start at its network address.")
    block_end = ip_to_int(parent["broadcast"])
    rows = []
    for name, needed in sorted(departments, key=host_count, reverse=True):
        if not isinstance(needed, int) or needed < 1:
            raise ValueError("Every department must need at least one host.")
        #grow each block until it has enough usable host addresses
        size, prefix = 4, 30
        while size - 2 < needed:
            size *= 2
            prefix -= 1

        #move forward if this address is not a valid subnet starting point
        start = next_address
        remainder = start % size
        if remainder != 0:
            start = start + size - remainder
        if start + size - 1 > block_end:
            raise ValueError(f"Not enough addresses in {block} for {name} ({needed} hosts).")
        info = subnet_info(f"{int_to_ip(start)}/{prefix}")
        rows.append({"name": name, "needed": needed, "info": info,
                     "wasted": info["usable_hosts"] - needed})
        next_address = start + size
    return rows

#load the routing table and check its required columns and network addresses
def read_routes(filename):
    routes = []
    with open(filename, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        for column in ("prefix", "next_hop", "interface"):
            if column not in columns:
                raise ValueError("CSV needs prefix,next_hop,interface columns")
        for row in reader:
            route = {}
            for column in ("prefix", "next_hop", "interface"):
                route[column] = row[column].strip()
            info = subnet_info(route["prefix"])
            if info["address"] != info["network"]:
                raise ValueError(f"Route must use a network address: {route['prefix']}")
            routes.append(route)
    return routes

#choose the matching route with the most network bits
def choose_route(destination, routes):
    ip_to_int(destination)
    winner = None
    longest = -1
    for route in routes:
        network, prefix_text = route["prefix"].split("/")
        prefix = read_prefix(prefix_text)
        if same_subnet(destination, network, prefix) and prefix > longest:
            winner, longest = route, prefix
    return winner

def ipv6_info(address, other=None):
    first = ipaddress.IPv6Address(address)
    result = {"compressed": first.compressed, "expanded": first.exploded}
    if other is not None:
        second = ipaddress.IPv6Address(other)
        #the first four ipv6 groups are the first 64 bits
        first_network = first.exploded.split(":")[:4]
        second_network = second.exploded.split(":")[:4]
        result["same_64"] = first_network == second_network
    return result

#build an ipv6 interface id from a mac address
def eui64(mac):
    parts = mac.replace("-", ":").split(":")
    if len(parts) != 6:
        raise ValueError("Use a six byte MAC like 00:11:22:33:44:55")
    values = []
    for part in parts:
        if len(part) != 2:
            raise ValueError("Each MAC part needs two hexadecimal digits")
        for character in part:
            if character not in "0123456789abcdefABCDEF":
                raise ValueError("MAC bytes must contain hexadecimal digits")
        values.append(int(part, 16))
    #flip the local address bit and insert ff and fe in the middle
    values[0] ^= 2
    values.insert(3, 255)
    values.insert(4, 254)
    groups = []
    for index in range(0, 8, 2):
        groups.append(f"{values[index]:02x}{values[index + 1]:02x}")
    return ":".join(groups)

#set up the terminal commands and run the selected option
def main():
    parser = argparse.ArgumentParser(description="Basic SubnetLab for Project 2")
    commands = parser.add_subparsers(dest="command", required=True)
    info = commands.add_parser("info", help="Calculate one IPv4 subnet")
    info.add_argument("cidr")
    same = commands.add_parser("same", help="Check if two addresses share a subnet")
    same.add_argument("first")
    same.add_argument("second")
    same.add_argument("prefix")
    plan = commands.add_parser("plan", help="Print your company VLSM plan")
    plan.add_argument("--x", type=int, default=X)
    plan.add_argument("--block", help="Override the parent block; also useful to test overflow")
    route = commands.add_parser("route", help="Look up one or more IPv4 destinations")
    route.add_argument("destinations", nargs="+")
    route.add_argument("--file", default=str(Path(__file__).with_name("routes.csv")))
    ipv6 = commands.add_parser("ipv6", help="Compress/expand IPv6 and optionally compare /64")
    ipv6.add_argument("address")
    ipv6.add_argument("--other")
    mac = commands.add_parser("eui64", help="Build a modified EUI-64 interface ID")
    mac.add_argument("mac")
    args = parser.parse_args()

    try:
        if args.command == "info":
            result = subnet_info(args.cidr)
            for key, value in result.items():
                print(f"{key.replace('_', ' ').title():14}: {value}")
            print("\nBit-by-bit calculation:")
            print_and(result["address"], result["prefix"])
        elif args.command == "same":
            direct = same_subnet(args.first, args.second, args.prefix)
            print_and(args.first, args.prefix)
            print()
            print_and(args.second, args.prefix)
            print("\nDecision:", "deliver directly" if direct else "send to gateway")
            print("This checks subnet membership; actual delivery also needs a usable host and link.")
        elif args.command == "plan":
            departments = company_departments(args.x)
            block = args.block or f"{args.x}.0.0.0/16"
            rows = vlsm_plan(block, departments)
            print(f"X = {args.x}; company block = {block}")
            print("Assumption: the guide's X.0.0/16 means X.0.0.0/16.")
            print(f"{'Name':15} {'Need':>4} {'Subnet':19} {'Usable range':29} {'Broadcast':15} Waste")
            for row in rows:
                item = row["info"]
                subnet = f"{item['network']}/{item['prefix']}"
                host_range = f"{item['first_host']} - {item['last_host']}"
                print(f"{row['name']:15} {row['needed']:4} {subnet:19} {host_range:29} "
                      f"{item['broadcast']:15} {row['wasted']}")
            print("Waste = usable capacity minus required hosts; network/broadcast are excluded.")
        elif args.command == "route":
            routes = read_routes(args.file)
            for destination in args.destinations:
                winner = choose_route(destination, routes)
                if winner is None:
                    print(f"{destination}: no matching route")
                else:
                    print(f"{destination}: {winner['prefix']} via {winner['next_hop']} "
                          f"on {winner['interface']}; longest matching prefix wins.")
            print("Equal-length ties keep the first row; metrics/policy routing are outside this tool.")
        elif args.command == "ipv6":
            for key, value in ipv6_info(args.address, args.other).items():
                print(f"{key}: {value}")
        elif args.command == "eui64":
            print("Modified EUI-64 interface ID:", eui64(args.mac))
    except (ValueError, OSError) as error:
        parser.exit(2, f"Error: {error}\n")

if __name__ == "__main__":
    main()