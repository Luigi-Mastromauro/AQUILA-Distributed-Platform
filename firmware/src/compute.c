/*
 * compute.c - Aquila use case: Reconfigurable computing (prime counting kernel)
 *
 *  Created on: Nov 29, 2023
 *      Author: dcdealme
 */

#include <stdio.h>
#include <string.h>
#include "xilmfs.h" // to interact with file system
#include "config_apps.h"
#include "myserver_utils.h"

#define PARAMS_FILENAME "params.txt"

void send_error_message(char * msg)
{
//	tcp_send_message(msg, HEAD_TCP_SERVER_IP, HEAD_TCP_SERVER_PORT);
	udp_send_message(msg, HEAD_UDP_SERVER_IP, HEAD_UDP_SERVER_PORT);
}

// Reconfigurable use case: params.txt holds "a b"; the board counts the primes
// in [a, b]. This is the kind of kernel that is moved to the FPGA fabric:
// here it runs on the ARM CPU while the board carries the configuration's
// own bitstream (built by Aquila with Vivado).
static int is_prime(unsigned int x)
{
	unsigned int d;
	if (x < 2) return 0;
	if (x % 2 == 0) return x == 2;
	for (d = 3; d * d <= x; d += 2)
		if (x % d == 0) return 0;
	return 1;
}

void
compute(char *buffer, uint16_t buffer_len)
{
	int fd;
	unsigned int a, b, x, count = 0;

	if (mfs_exists_file(PARAMS_FILENAME) != 1) {
		send_error_message("Unable to open parameters file!\r\n");
		return;
	}
	fd = mfs_file_open(PARAMS_FILENAME, MFS_MODE_READ);
	memset(buffer, 0, buffer_len);
	if (mfs_file_read(fd, buffer, buffer_len - 1) <= 0) {
		mfs_file_close(fd);
		send_error_message("Problem while reading the parameters file!\r\n");
		return;
	}
	mfs_file_close(fd);

	if (sscanf(buffer, "%u %u", &a, &b) != 2 || a > b || b - a > 2000000) {
		send_error_message("The content of the file is not valid!\r\n");
		return;
	}
	for (x = a; x <= b; x++) {
		count += is_prime(x);
		if (x == 0xFFFFFFFFu) break;
	}
	sprintf(buffer, "%u\n\r", count);
	udp_send_message(buffer, HEAD_UDP_SERVER_IP, HEAD_UDP_SERVER_PORT);
}
