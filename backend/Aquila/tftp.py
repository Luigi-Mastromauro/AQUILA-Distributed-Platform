"""
Minimal TFTP client (RFC 1350, octet mode, upload only).

The boards run the lwIP TFTP server from sample_project (tftpserver.c) and
store the received file in the memory file system, where compute.c reads it.
Implemented here so the API does not depend on tftpy being installed.
"""
import socket
import struct

OP_WRQ, OP_DATA, OP_ACK, OP_ERROR = 2, 3, 4, 5
BLOCK_SIZE = 512


class TftpError(Exception):
    pass


def upload(host, remote_name, data, port=69, timeout=2.0, retries=4):
    """Upload `data` (bytes) to `host` as `remote_name`."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        request = struct.pack("!H", OP_WRQ) + remote_name.encode() + b"\0octet\0"
        server_addr = None

        def exchange(packet, dest, expected_block):
            """Send packet, wait for the matching ACK; returns the server's address."""
            for _ in range(retries + 1):
                sock.sendto(packet, dest)
                while True:
                    try:
                        reply, addr = sock.recvfrom(1024)
                    except socket.timeout:
                        break
                    if addr[0] != host or len(reply) < 4:
                        continue
                    opcode, value = struct.unpack("!HH", reply[:4])
                    if opcode == OP_ERROR:
                        message = reply[4:].split(b"\0")[0].decode(errors="replace")
                        raise TftpError("TFTP error %d from %s: %s" % (value, host, message))
                    if opcode == OP_ACK and value == expected_block:
                        return addr
            raise TftpError("TFTP timeout waiting for ACK %d from %s" % (expected_block, host))

        # The server answers the WRQ from a new port (its transfer id).
        server_addr = exchange(request, (host, port), 0)

        block = 1
        offset = 0
        while True:
            chunk = data[offset:offset + BLOCK_SIZE]
            packet = struct.pack("!HH", OP_DATA, block & 0xFFFF) + chunk
            exchange(packet, server_addr, block & 0xFFFF)
            offset += len(chunk)
            block += 1
            if len(chunk) < BLOCK_SIZE:
                break
    finally:
        sock.close()
