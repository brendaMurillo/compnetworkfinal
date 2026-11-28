import ipaddress
import unittest
from pathlib import Path
import subnetlab as lab

#compare our results with python and check the other required features
class TestSubnetLab(unittest.TestCase):

    #reuse these checks for different ipv4 subnets
    def check_subnet(self, address):
        result = lab.subnet_info(address)
        expected = ipaddress.ip_network(address, strict=False)
        self.assertEqual(result["network"], str(expected.network_address))
        self.assertEqual(result["broadcast"], str(expected.broadcast_address))
        self.assertEqual(result["mask"], str(expected.netmask))
        self.assertEqual(result["block_size"], expected.num_addresses)

        if expected.prefixlen >= 31:
            first = expected.network_address
            last = expected.broadcast_address
            usable = expected.num_addresses
        else:
            first = expected.network_address + 1
            last = expected.broadcast_address - 1
            usable = expected.num_addresses - 2

        self.assertEqual(result["first_host"], str(first))
        self.assertEqual(result["last_host"], str(last))
        self.assertEqual(result["usable_hosts"], usable)

    def check_same(self, first, second, prefix):
        first_network = ipaddress.ip_network(f"{first}/{prefix}", strict=False)
        second_network = ipaddress.ip_network(f"{second}/{prefix}", strict=False)
        expected = first_network == second_network
        self.assertEqual(lab.same_subnet(first, second, prefix), expected)

    #check the chosen prefix against the expected network
    def check_route(self, address, prefix):
        filename = Path(__file__).with_name("routes.csv")
        routes = lab.read_routes(filename)
        result = lab.choose_route(address, routes)
        expected = ipaddress.ip_network(prefix)
        self.assertIsNotNone(result)
        self.assertEqual(result["prefix"], str(expected))
        self.assertIn(ipaddress.ip_address(address), expected)

        for route in routes:
            network = ipaddress.ip_network(route["prefix"])
            if ipaddress.ip_address(address) in network:
                self.assertGreaterEqual(expected.prefixlen, network.prefixlen)

    #check subnet details including the special prefixes and the class trick case
    def test_subnet_27(self):
        self.check_subnet("172.16.20.77/27")

    def test_subnet_25_low(self):
        self.check_subnet("192.168.5.10/25")

    def test_subnet_25_high(self):
        self.check_subnet("192.168.5.200/25")

    def test_subnet_24(self):
        self.check_subnet("192.168.1.50/24")

    def test_subnet_16(self):
        self.check_subnet("7.0.20.10/16")

    def test_subnet_8(self):
        self.check_subnet("10.20.30.40/8")

    def test_subnet_20(self):
        self.check_subnet("172.20.47.99/20")

    def test_subnet_28(self):
        self.check_subnet("192.168.3.89/28")

    def test_subnet_30(self):
        self.check_subnet("192.168.1.9/30")

    def test_subnet_31(self):
        self.check_subnet("192.168.1.10/31")

    def test_subnet_32(self):
        self.check_subnet("192.168.1.10/32")

    def test_subnet_0(self):
        self.check_subnet("8.8.8.8/0")

    def test_last_ipv4_address(self):
        self.check_subnet("255.255.255.255/32")

    #check when addresses share a network and when they need a gateway
    def test_same_24(self):
        self.check_same("192.168.1.10", "192.168.1.20", 24)

    def test_different_24(self):
        self.check_same("192.168.1.10", "192.168.2.20", 24)

    def test_same_25(self):
        self.check_same("192.168.5.10", "192.168.5.100", 25)

    def test_different_25(self):
        self.check_same("192.168.5.10", "192.168.5.200", 25)

    def test_same_0(self):
        self.check_same("1.2.3.4", "200.1.2.3", 0)

    def test_different_32(self):
        self.check_same("192.168.1.10", "192.168.1.11", 32)

    #check ten destinations using the provided sample routing table
    def test_route_default(self):
        self.check_route("8.8.8.8", "0.0.0.0/0")

    def test_route_second_default(self):
        self.check_route("1.1.1.1", "0.0.0.0/0")

    def test_route_8(self):
        self.check_route("10.9.8.7", "10.0.0.0/8")

    def test_route_16(self):
        self.check_route("10.1.9.1", "10.1.0.0/16")

    def test_route_24(self):
        self.check_route("10.1.2.10", "10.1.2.0/24")

    def test_route_25(self):
        self.check_route("10.1.2.200", "10.1.2.128/25")

    def test_route_12(self):
        self.check_route("172.20.1.1", "172.16.0.0/12")

    def test_route_local(self):
        self.check_route("192.168.1.20", "192.168.1.0/24")

    def test_route_single_host(self):
        self.check_route("192.168.1.50", "192.168.1.50/32")

    def test_route_unlisted_network(self):
        self.check_route("192.168.5.200", "0.0.0.0/0")

    #check the company sizes subnet assignments and lack of address space
    def test_company_sizes(self):
        expected = [("Engineering", 127), ("Sales", 67), ("HR", 32),
                    ("Servers", 10), ("Router link 1", 2),
                    ("Router link 2", 2), ("Router link 3", 2)]
        self.assertEqual(lab.company_departments(7), expected)

    def test_company_plan(self):
        rows = lab.vlsm_plan("7.0.0.0/16", lab.company_departments(7))
        expected = ["7.0.0.0/24", "7.0.1.0/25", "7.0.1.128/26",
                    "7.0.1.192/28", "7.0.1.208/30",
                    "7.0.1.212/30", "7.0.1.216/30"]
        parent = ipaddress.ip_network("7.0.0.0/16")
        self.assertEqual(len(rows), len(expected))

        for index in range(len(rows)):
            row = rows[index]
            info = row["info"]
            network = ipaddress.ip_network(f"{info['network']}/{info['prefix']}")
            self.assertEqual(network, ipaddress.ip_network(expected[index]))
            self.assertTrue(network.subnet_of(parent))
            self.assertGreaterEqual(info["usable_hosts"], row["needed"])
            self.assertEqual(row["wasted"], network.num_addresses - 2 - row["needed"])
            self.assertLess(network.num_addresses // 2 - 2, row["needed"])

    def test_largest_group_first(self):
        rows = lab.vlsm_plan("192.168.0.0/24", [("Small", 2), ("Large", 100)])
        self.assertEqual(rows[0]["name"], "Large")
        self.assertEqual(rows[0]["info"]["network"], "192.168.0.0")
        self.assertEqual(rows[0]["info"]["prefix"], 25)

    def test_not_enough_addresses(self):
        with self.assertRaises(ValueError):
            lab.vlsm_plan("192.168.0.0/28", lab.company_departments(7))

    #check ipv6 formatting subnet comparisons and both directions of the mac bit flip
    def test_ipv6_formats(self):
        addresses = ["2001:0db8:0007:0001:0000:0000:0000:0009",
                     "2001:db8:7:2::abcd", "fe80::1", "::1", "2001:db8::"]
        for address in addresses:
            result = lab.ipv6_info(address)
            expected = ipaddress.IPv6Address(address)
            self.assertEqual(result["compressed"], expected.compressed)
            self.assertEqual(result["expanded"], expected.exploded)

    def test_ipv6_same_network(self):
        first = "2001:db8:7:1::9"
        second = "2001:db8:7:1::abcd"
        network = ipaddress.ip_network(f"{first}/64", strict=False)
        expected = ipaddress.ip_address(second) in network
        self.assertEqual(lab.ipv6_info(first, second)["same_64"], expected)

    def test_ipv6_different_network(self):
        first = "2001:db8:7:1::9"
        second = "2001:db8:7:2::9"
        network = ipaddress.ip_network(f"{first}/64", strict=False)
        expected = ipaddress.ip_address(second) in network
        self.assertEqual(lab.ipv6_info(first, second)["same_64"], expected)

    def test_eui64_first_mac(self):
        self.assertEqual(lab.eui64("00:11:22:33:44:55"), "0211:22ff:fe33:4455")

    def test_eui64_second_mac(self):
        self.assertEqual(lab.eui64("02:00:00:00:07:01"), "0000:00ff:fe00:0701")

    #check address conversion binary display and address labels
    def test_address_conversion(self):
        for address in ("0.0.0.0", "192.168.1.10", "255.255.255.255"):
            expected = int(ipaddress.IPv4Address(address))
            self.assertEqual(lab.ip_to_int(address), expected)
            self.assertEqual(lab.int_to_ip(expected), address)

    def test_binary_format(self):
        expected = "11000000.10101000.00000001.00000001"
        self.assertEqual(lab.binary_ip("192.168.1.1"), expected)

    def test_address_labels(self):
        for address in ("10.1.2.3", "172.16.1.1", "192.168.1.1"):
            self.assertEqual(lab.address_scope(address), "private (RFC 1918)")
        self.assertEqual(lab.address_scope("8.8.8.8"), "public/global")
        self.assertEqual(lab.address_scope("127.0.0.1"), "special-use / non-public")

    #check that invalid inputs raise errors and missing routes return none
    def test_invalid_ip(self):
        for address in ("256.1.1.1", "1.2.3", "01.2.3.4"):
            with self.assertRaises(ValueError):
                lab.ip_to_int(address)

    def test_invalid_prefix(self):
        for prefix in ("/33", "/-1"):
            with self.assertRaises(ValueError):
                lab.read_prefix(prefix)

    def test_invalid_mac(self):
        for address in ("00:11:22:33:44:zz", "00:11:22"):
            with self.assertRaises(ValueError):
                lab.eui64(address)

    def test_no_matching_route(self):
        routes = [{"prefix": "10.0.0.0/8", "next_hop": "192.168.1.1", "interface": "lab"}]
        self.assertIsNone(lab.choose_route("8.8.8.8", routes))
        self.assertIsNone(lab.choose_route("8.8.8.8", []))

if __name__ == "__main__":
    unittest.main()