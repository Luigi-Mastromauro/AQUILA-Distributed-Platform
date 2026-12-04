/*
 * node_tcp_client.c
 *
 *  Created on: Dec 5, 2023
 *      Author: dcdealme
 */

#include <string.h>

#include "lwipopts.h"
#include "lwip/ip_addr.h"
#include "lwip/err.h"
#include "lwip/udp.h"
#include "lwip/inet.h"
#include "xil_printf.h"
#include <sleep.h>

#include "platform.h"
#include "myserver_utils.h"
#include "config_apps.h"



void udp_send_message(char *message, char *dst_ip  , uint16_t dst_port)
{
	struct udp_pcb* pcb;
	struct pbuf *packet;
	ip_addr_t remote_addr;
	err_t err;

	uint16_t msg_len = strlen(message);

	// Check if destination is valid
	err = inet_aton(dst_ip, &remote_addr);
	if (!err) {
		xil_printf("Invalid UDP Server IP address: %d\r\n", err);
		return;
	}

	// Allocate packet and copy message to it
	packet = pbuf_alloc(PBUF_TRANSPORT, msg_len, PBUF_POOL);
	if (!packet) {
		xil_printf("error allocating pbuf to send\r\n");
		return;
	} else {
		memcpy(packet->payload, message, msg_len);
	}

	// Create Client PCB
	pcb = udp_new();
	if (!pcb) {
		xil_printf("Error in PCB creation. out of memory\r\n");
		pbuf_free(packet);
		return;
	}

	// Don't need the lines bellow if we use udp_sendto
	// Copy dest ip and dest port to the pcb
//	err = udp_connect(pcb, &remote_addr, dst_port);
//	if (err != ERR_OK) {
//		xil_printf("udp_client: Error on udp_connect: %d\r\n", err);
//		udp_remove(pcb);
//		pbuf_free(packet);
//		return;
//	}

	// Check if this sleep is actually needed
	//usleep(10);

	// Send packet
//	err = udp_send(pcb, packet);
#ifdef UART_DEBUG
	xil_printf("Sendind Message!\r\n");
#endif
	err = udp_sendto(pcb, packet, &remote_addr, dst_port);
	if (err != ERR_OK) {
		xil_printf("Error on udp_send: %d\r\n", err);
	}

	// Deallocate pcb and packet
	udp_remove(pcb);
	pbuf_free(packet);
}

void broadcast_message(char *message, uint16_t dst_port)
{
	struct udp_pcb* pcb;
	struct pbuf *packet;
	ip_addr_t remote_addr;
	err_t err;

	uint16_t msg_len = strlen(message);

	// Check if destination is valid
	err = inet_aton(BROADCAST_IP, &remote_addr);
	if (!err) {
		xil_printf("Invalid UDP Server IP address: %d\r\n", err);
		return;
	}

	// Allocate packet and copy message to it
	packet = pbuf_alloc(PBUF_TRANSPORT, msg_len, PBUF_POOL);
	if (!packet) {
		xil_printf("error allocating pbuf to send\r\n");
		return;
	} else {
		memcpy(packet->payload, message, msg_len);
	}

	// Create Client PCB
	pcb = udp_new();
	if (!pcb) {
		xil_printf("Error in PCB creation. out of memory\r\n");
		pbuf_free(packet);
		return;
	}

	//ip_set_option(pcb, SOF_BROADCAST);

	// Don't need the lines bellow if we use udp_sendto
	// Copy dest ip and dest port to the pcb
//	err = udp_connect(pcb, &remote_addr, dst_port);
//	if (err != ERR_OK) {
//		xil_printf("udp_client: Error on udp_connect: %d\r\n", err);
//		udp_remove(pcb);
//		pbuf_free(packet);
//		return;
//	}

	// Check if this sleep is actually needed
	//usleep(10);

	// Send packet
//	err = udp_send(pcb, packet);
	xil_printf("Sending Message: %s, with length %u \r\n", packet->payload, packet->tot_len );
	err = udp_sendto(pcb, packet, &remote_addr, dst_port);
	xil_printf("Message sent \r\n");
	if (err != ERR_OK) {
		xil_printf("Error on udp_send: %d\r\n", err);
	}

	// Deallocate pcb and packet
	udp_remove(pcb);
	pbuf_free(packet);
}
