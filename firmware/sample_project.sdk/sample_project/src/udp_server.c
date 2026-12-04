/*
 * Copyright (C) 2009 - 2018 Xilinx, Inc.
 * All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without modification,
 * are permitted provided that the following conditions are met:
 *
 * 1. Redistributions of source code must retain the above copyright notice,
 *    this list of conditions and the following disclaimer.
 * 2. Redistributions in binary form must reproduce the above copyright notice,
 *    this list of conditions and the following disclaimer in the documentation
 *    and/or other materials provided with the distribution.
 * 3. The name of the author may not be used to endorse or promote products
 *    derived from this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR ``AS IS'' AND ANY EXPRESS OR IMPLIED
 * WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
 * MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT
 * SHALL THE AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
 * EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT
 * OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 * INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 * CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING
 * IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY
 * OF SUCH DAMAGE.
 *
 */

#include <stdio.h>
#include <string.h>

#include "lwip/err.h"
#include "lwip/udp.h"
#include "lwip/igmp.h" // needed for multicast
#include "lwip/inet.h"

#include "xil_printf.h"

#include "myserver_utils.h"

#include "config_apps.h"

extern uint16_t sw;

struct packet
{
	uint8_t request;
	char data [BUFFER_SIZE];
};

int transfer_udp_server_data() {
	return 0;
}

void print_udp_server_app_header()
{
	xil_printf("\n\r\n\r-----lwIP UDP server ------\n\r");
}

static struct packet *
payload_to_packet(char *payload, struct packet *pckt)
{
	if (!strncmp(payload, "PING", 4))
	{
		pckt->request = PING_REQUEST;
		pckt->data[0] = '\0';
	}
	else if (!strncmp(payload, "COMP", 4))
	{
		pckt->request = COMPUTE_REQUEST;
		strncpy(pckt->data, &payload[4], BUFFER_SIZE);
		pckt->data[BUFFER_SIZE-1] = '\0';
	}
//	else if (!strncmp(payload, "EXIT", 4))
//	{
//		pckt->request = EXIT_REQUEST;
//		pckt->data[0] = '\0';
//	}
	else
	{
		pckt->request = BAD_REQUEST; // BAD_REQUEST
		pckt->data[0] = '\0';
	}

	return pckt;
}


static void
generate_response(struct pbuf* p, struct packet *pckt)
{
	char * payload = (char *)p->payload;

	payload_to_packet(payload, pckt);
	switch(pckt->request)
	{
		case BAD_REQUEST:
			strncpy(payload, "BAD REQUEST\n\r", BUFFER_SIZE);
			break;
		case PING_REQUEST:
			strncpy(payload, "PONG\n\r", BUFFER_SIZE);
			break;
		case COMPUTE_REQUEST:
			strncpy(payload, "OK\n\r", BUFFER_SIZE);
//		case EXIT_REQUEST:
//			strncpy(payload, "CLOSING CONNECTION", BUFFER_SIZE);
	}
	p->len = strlen(payload);
	p->tot_len = strlen(payload);
}

void udp_receive_callback( void* arg,              // User argument - udp_recv `arg` parameter
                           struct udp_pcb* upcb,   // Receiving Protocol Control Block
                           struct pbuf* p,         // Pointer to Datagram
                           const ip_addr_t* addr,  // Address of sender
                           u16_t port )            // Sender port
{

	char * message_payload;
	struct packet pckt;

#ifdef UART_DEBUG
	// Process datagram here (non-blocking code)
	xil_printf("-----------------------------------------\r\n");
	xil_printf("Sender IP: %s\r\n", inet_ntoa(*addr));
	xil_printf("Received payload: %s\r\n", (char *)p->payload);
#endif

	message_payload = (char *)p->payload;
	strupr(message_payload);
	generate_response(p, &pckt);

#ifdef UART_DEBUG
	xil_printf("Sending back: %s", p->payload);
	xil_printf("-----------------------------------------\r\n");
#endif

	udp_sendto(upcb, p, addr, port);

	if (pckt.request == COMPUTE_REQUEST)
	{
		// Perform computation on the packet data
		compute(pckt.data, BUFFER_SIZE);
	}

	// Must free receive pbuf before return
	pbuf_free(p);
}


int start_udp_server_application()
{
	struct udp_pcb *pcb;
	err_t err;

	/* create new TCP PCB structure */
	pcb = udp_new();
	if (!pcb) {
		xil_printf("UDP server: Error creating PCB. Out of Memory\r\n");
		return -1;
	}

/////////////////////
    // Bind the UDP PCB to a specific multicast address and port
    //ip_addr_t multicast_addr;
    //IP_ADDR4(&multicast_addr, 239, 1, 2, 3);
    //udp_bind(udp_multicast_pcb, IP_ANY_TYPE, MULTICAST_PORT);
    //udp_connect(udp_multicast_pcb, &multicast_addr, MULTICAST_PORT);

/////////////////////

	/* bind to specified @port */
	err = udp_bind(pcb, IP_ANY_TYPE, UDP_SERVER_PORT);
	if (err != ERR_OK) {
		xil_printf("UDP server: Unable to bind to port");
		xil_printf(" %d: err = %d\r\n", UDP_SERVER_PORT, err);
		udp_remove(pcb);
		return err;
	}

    // Join the multicast group
//	ip_addr_t multicast_group;
//	uint16_t board_number = sw;
//	if (board_number % 2 == 0)
//	{
//		ip_addr_t multicast_group;
//		IP_ADDR4(&multicast_group, 239, 1, 2, 3);
//		igmp_joingroup(IP_ADDR_ANY, &multicast_group);
//	}
//	else
//	{
//		IP_ADDR4(&multicast_group, 239, 1, 2, 4);
//		igmp_joingroup(IP_ADDR_ANY, &multicast_group);
//	}

	/* specify callback to use for incoming connections */
	udp_recv(pcb, udp_receive_callback, NULL);

	xil_printf("UDP server started @ port %d\n\r", UDP_SERVER_PORT);

	return 0;
}
