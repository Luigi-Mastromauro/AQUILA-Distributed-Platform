/*
 * compute.c - Aquila use case: Edge computing (sensor aggregation)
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

// Edge use case: params.txt holds the raw readings of a sensor node
// (integers separated by spaces or new lines, e.g. temperatures in tenths
// of a degree). The board aggregates them locally and sends back only the
// mean, so the head node receives one number instead of the raw stream.
#define MAX_READINGS 256

void
compute(char *buffer, uint16_t buffer_len)
{
	int fd, n = 0, value, used;
	long sum = 0;
	char *p;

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

	p = buffer;
	while (n < MAX_READINGS && sscanf(p, "%d%n", &value, &used) == 1) {
		sum += value;
		n++;
		p += used;
	}
	if (n == 0) {
		send_error_message("The content of the file is not valid!\r\n");
		return;
	}

	// mean with two decimals, integer arithmetic only
	long scaled = (sum * 100) / n;
	long whole = scaled / 100;
	long frac = scaled % 100;
	if (frac < 0) frac = -frac;
	sprintf(buffer, "%s%ld.%02ld\n\r", (scaled < 0 && whole == 0) ? "-" : "", whole, frac);
	udp_send_message(buffer, HEAD_UDP_SERVER_IP, HEAD_UDP_SERVER_PORT);
}
