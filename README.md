run in folder terminal
python3 --version
python3 subnetlab.py info 172.16.20.77/27
python3 subnetlab.py info 192.168.5.10/25
python3 subnetlab.py info 192.168.5.200/25
python3 subnetlab.py info 10.1.2.3/16
python3 subnetlab.py info 192.168.1.130/26
python3 subnetlab.py same 192.168.1.10 192.168.1.20 /24
python3 subnetlab.py same 192.168.5.10 192.168.5.100 /25
python3 subnetlab.py same 192.168.5.10 192.168.5.200 /25
python3 subnetlab.py same 192.168.1.10 192.168.2.20 /24
python3 subnetlab.py plan
python3 subnetlab.py plan --block 192.168.0.0/28 
python3 subnetlab.py route 8.8.8.8 10.9.8.7 10.1.9.1 10.1.2.10 10.1.2.200 172.20.1.1 192.168.1.20 192.168.1.50 1.1.1.1 192.168.5.200
python3 subnetlab.py ipv6 2001:0db8:0007:0001:0000:0000:0000:0009
python3 subnetlab.py ipv6 2001:db8:7:2::abcd
python3 subnetlab.py ipv6 fe80::1
python3 subnetlab.py ipv6 ::1
python3 subnetlab.py ipv6 2001:db8::
python3 subnetlab.py ipv6 2001:db8:7:1::9 --other 2001:db8:7:1::abcd
python3 subnetlab.py ipv6 2001:db8:7:1::9 --other 2001:db8:7:2::9
python3 subnetlab.py eui64 00:11:22:33:44:55
python3 subnetlab.py eui64 02:00:00:00:07:01
python3 test_subnetlab.py -v

Sample output:
Network       : 172.16.20.64
Usable Hosts  : 30

Ran 45 tests in 0.005s
OK
network test:
networksetup -getinfo "Wi-Fi"
netstat -rn -f inet
route -n get 8.8.8.8

ChatGPT helped create the sample CSV, ensure check that requirements were met, helped think of tests, and designing the diagram. The CSV is invented practice data after not finding one on kaggle. . 
I also used the course guide and Python's standard librarys
