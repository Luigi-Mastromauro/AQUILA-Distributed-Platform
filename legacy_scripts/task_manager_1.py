import socket
import time

FPGA_ADDRESSES = ["10.0.0.1", "10.0.0.2", "10.0.0.3", "10.0.0.6", "10.0.0.7"]
PORT = 40001
MONITOR_FILE = "monitor.txt"
TIMEOUT = 10 

def read_monitor_file():
    status = {}
    with open(MONITOR_FILE, "r") as f:
        for line in f:
            addr, state = line.strip().split(":")
            status[addr] = state
    return status

def write_monitor_file(status):
    with open(MONITOR_FILE, "w") as f:
        for addr, state in status.items():
            f.write(f"{addr}:{state}\n")

def send_task_to_fpga(address):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(b"COMP", (address, PORT))
        return True

def check_fpga_response(s):
    try:
        data, addr = s.recvfrom(1024)
        print(f"Received from {addr}: {data.decode('utf-8')}")
        return addr[0], data.decode('utf-8')
    except socket.timeout:
        print("Timeout occurred while waiting for response.")
        return None, None

def manage_task():
    status = read_monitor_file()
    
    for address in FPGA_ADDRESSES:
        if status.get(address) == "free":
            print(f"Setting up listener and sending task to {address}")
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.bind(("0.0.0.0", 50001))
                s.settimeout(TIMEOUT)
                print("UDP server listening on port: 50001")

                if send_task_to_fpga(address):
                    status[address] = "busy"
                    write_monitor_file(status)
                    
                    print("Waiting for response...")
                    addr, response = check_fpga_response(s)
                    if addr == address:
                        print(f"Task completed by {address}, result: {response}")
                        status[address] = "free"
                        write_monitor_file(status)
                    else:
                        print(f"Failed to receive response from {address}")
                        status[address] = "free"
                        write_monitor_file(status)
                else:
                    print(f"Failed to send task to {address}")
                    status[address] = "free"
                    write_monitor_file(status)

if __name__ == "__main__":
    manage_task()

