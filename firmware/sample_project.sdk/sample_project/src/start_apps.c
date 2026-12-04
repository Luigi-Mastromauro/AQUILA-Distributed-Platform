/*
 * start_apps.c
 *
 *  Created on: Feb 7, 2024
 *      Author: dcdealme
 */

#include "config_apps.h"
#include "platform_fs.h"

// Declaration of all start appp functions
int start_tcp_server_application();
int start_udp_server_application();
int start_web_application();
int start_tftp_application();

// Declaration of all print header functions
void print_tcp_server_app_header();
void print_udp_server_app_header();
void print_web_app_header();
void print_tftp_app_header();

// Declaration of all transfer data functions
int transfer_tcp_server_data();
int transfer_udp_server_data();
int transfer_web_data();
int transfer_tftp_data();


// Start all defined applications
void start_apps()
{
	if (WEB_SERVER_APP || TFTP_SERVER_APP)
		platform_init_fs(); // initialize file system
	if (TCP_SERVER_APP)
		start_tcp_server_application();
	if (UDP_SERVER_APP)
		start_udp_server_application();
	if (WEB_SERVER_APP)
		start_web_application();
	if (TFTP_SERVER_APP)
		start_tftp_application();
}

// Print all defined application headers
void print_app_headers()
{
	if (TCP_SERVER_APP)
		print_tcp_server_app_header();
	if (UDP_SERVER_APP)
		print_udp_server_app_header();
	if (WEB_SERVER_APP)
		print_web_app_header();
	if (TFTP_SERVER_APP)
		print_tftp_app_header();
}

// Combine all transfer data functions
void transfer_data()
{
	if (TCP_SERVER_APP)
		transfer_tcp_server_data();
	if (UDP_SERVER_APP)
		transfer_udp_server_data();
	if (WEB_SERVER_APP)
		transfer_web_data();
	if (TFTP_SERVER_APP)
		transfer_tftp_data();
}
