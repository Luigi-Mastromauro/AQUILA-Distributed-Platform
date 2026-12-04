/*
 * node_tcp_client_server.h
 *
 *  Created on: Dec 12, 2023
 *      Author: dcdealme
 */

#define BUFFER_SIZE 1024

#define MAX_CONNECTIONS 1 // this logic is not working yet

// Types of requests
#define BAD_REQUEST     0
#define PING_REQUEST    1
#define COMPUTE_REQUEST 2
#define EXIT_REQUEST    3

// function declarations
void compute(char *buffer, uint16_t buffer_len);
void tcp_send_message(char *message, char *dst_ip, uint16_t dst_port);
void udp_send_message(char *message, char *dst_ip, uint16_t dst_port);
void broadcast_message(char *message, uint16_t dst_port);
