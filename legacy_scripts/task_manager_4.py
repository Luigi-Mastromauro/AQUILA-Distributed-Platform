import socket
import time
import os
from tftpy import TftpClient

FPGA_ADDRESSES = [
      "10.0.0.1", "10.0.0.2", "10.0.0.3", "10.0.0.6", "10.0.0.7", "10.0.0.8",
    "10.0.0.9", "10.0.0.10", "10.0.0.11", "10.0.0.12", "10.0.0.13", "10.0.0.14",
    "10.0.0.15", "10.0.0.16", "10.0.0.17", "10.0.0.18", "10.0.0.19", "10.0.0.20",
    "10.0.0.21", "10.0.0.22", "10.0.0.23", "10.0.0.24", "10.0.0.25", "10.0.0.26",
    "10.0.0.27", "10.0.0.28", "10.0.0.29", "10.0.0.30", "10.0.0.31", "10.0.0.32",
    "10.0.0.33", "10.0.0.34", "10.0.0.35", "10.0.0.36", "10.0.0.37", "10.0.0.38",
    "10.0.0.39", "10.0.0.40"
]
PORT = 40001
MONITOR_FILE = "monitor.txt"
RESULT_FILE = "results.txt"
TIMEOUT = 10
PARAMS_DIR = "PARAMS"

def read_monitor_file():
    status = {}
    with open(MONITOR_FILE, "r") as f:
        for line in f:
            parts = line.strip().split(":")
            if len(parts) == 2:
                addr, state = parts
                status[addr] = state
    return status

def write_monitor_file(status):
    with open(MONITOR_FILE, "w") as f:
        for addr, state in status.items():
            f.write(f"{addr}:{state}\n")

def write_result_file(result):
    with open(RESULT_FILE, "a") as f:
        f.write(result + "\n")

def send_params_to_fpga(address, params_file):
    client = TftpClient(address, 69)
    try:
      client.upload("params.txt", params_file)
      print(f"Params file successfully uploaded to {address}")
      return True
    except:
      print(f"Error uploading file to {address}")
      return False

#    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
#        with open(params_file, "rb") as f:
#            data = f.read()
#            s.sendto(data, (address, PORT))
#            return True

def send_task_to_fpga(address):
    params_file = os.path.join(PARAMS_DIR, f"params{FPGA_ADDRESSES.index(address) + 1}.txt")
    if send_params_to_fpga(address, params_file):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(b"COMP", (address, PORT))
            return True
    return False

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
            params_file = os.path.join(PARAMS_DIR, f"params{FPGA_ADDRESSES.index(address) + 1}.txt")
            print(f"Assigning {params_file} to {address}")
            print(f"Setting up listener and sending task to {address} marked as busy")
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.bind(("0.0.0.0", 50001))
                s.settimeout(TIMEOUT)
                print("UDP server listening on port: 50001")

                if send_task_to_fpga(address):
                    status[address] = "busy"
                    write_monitor_file(status)
                    start_time = time.time() 
                    print("Waiting for response...")
                    addr, response = check_fpga_response(s)
                    end_time = time.time()
                    elapsed_time = (end_time - start_time) * 1000  # Convert to milliseconds
                    if addr == address:
                        print(f"Task completed by {address}, result: {response} and {address} is free again")
                        status[address] = "free"
                        write_monitor_file(status)
                        write_result_file(f"{address}: {response}: Free, Time: {elapsed_time:.2f}ms")
                    else:
                        print(f"Failed to receive response from {address}")
                        status[address] = "free"
                        write_monitor_file(status)
                        write_result_file(f"{address}: Failed: Free, Time: {elapsed_time:.2f}ms")
                else:
                    print(f"Failed to send task to {address}")
                    status[address] = "free"
                    write_monitor_file(status)
                    write_result_file(f"{address}: Failed: Free")

if __name__ == "__main__":
    manage_task()

