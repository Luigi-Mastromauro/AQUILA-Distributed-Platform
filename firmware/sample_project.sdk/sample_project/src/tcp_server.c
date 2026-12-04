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
#include "lwip/tcp.h"

#include "xil_printf.h"

#include "config_apps.h"
#include "myserver_utils.h"

struct packet
{
	uint8_t request;
	char data [BUFFER_SIZE];
};

int transfer_tcp_server_data() {
	return 0;
}

void print_tcp_server_app_header()
{
#ifdef UART_DEBUG
	xil_printf("\n\r\n\r-----lwIP TCP multiply server ------\n\r");
	xil_printf("TCP multiply server started @ port %d\n\r", TCP_SERVER_PORT);
#endif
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
generate_response(char *payload, struct packet *pckt)
{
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
}

static void tcp_server_close(struct tcp_pcb *pcb)
{
	err_t err;

#ifdef UART_DEBUG
	xil_printf("[TCP SERVER] Closing server connection!\n\r");
#endif

	if (pcb != NULL) {
		// TODO: determine if callback should be set to null here.
		// If data is still waiting to be received, the recv callback
		// will not fire.
		tcp_recv(pcb, NULL);
		tcp_err(pcb, NULL);
		err = tcp_close(pcb);
		if (err != ERR_OK) {
			/* Free memory with abort */
			tcp_abort(pcb);
		}
	}

//	active_connections--;
}

/** Error callback, tcp session aborted */
static void tcp_server_err(void *arg, err_t err)
{
	struct tcp_pcb *pcb = (struct tcp_pcb*)arg;
	LWIP_UNUSED_ARG(err);
	tcp_server_close(pcb);
#ifdef UART_DEBUG
	xil_printf("[TCP SERVER] Connection aborted! Err: %d\n\r",err);
#endif
}

err_t tcp_recv_callback(void *arg, struct tcp_pcb *tpcb,
                               struct pbuf *p, err_t err)
{
	/* do not read the packet if we are not in ESTABLISHED state */
	if (!p) {
		tcp_close(tpcb);
		tcp_recv(tpcb, NULL);
		return ERR_OK;
	}

	/* indicate that the packet has been received */
	tcp_recved(tpcb, p->len);

	/* echo back the payload */
	/* in this case, we assume that the payload is < TCP_SND_BUF */
	if (tcp_sndbuf(tpcb) > p->len) {

		char buffer[BUFFER_SIZE];
		struct packet pckt;

		strncpy(buffer, (char *)p->payload, BUFFER_SIZE);

#ifdef UART_DEBUG
		// Print received packet
		xil_printf("Hey, I received the packet: %s\n\r", (char *)p->payload);
#endif

		strupr(buffer);
		generate_response(buffer, &pckt);

#ifdef UART_DEBUG
		// Print request number
		xil_printf("The number of the received request is %u\n\r", pckt.request);
#endif

		// Echo back the received values
		err = tcp_write(tpcb, buffer, strlen(buffer), 1);

		// Closing connection and starting computation
		tcp_server_close(tpcb);
		if (pckt.request == COMPUTE_REQUEST)
		{
			// Perform computation on the packet data
			compute(pckt.data, BUFFER_SIZE);
		}

		//err = tcp_write(tpcb, p->payload, p->len, 1);
	} else
#ifdef UART_DEBUG
		xil_printf("no space in tcp_sndbuf\n\r");
#endif

	/* free the received pbuf */
	pbuf_free(p);

	return ERR_OK;
}

err_t tcp_accept_callback(void *arg, struct tcp_pcb *newpcb, err_t err)
{
	static int connection = 1;

	/* set the receive callback for this connection */
	tcp_arg(newpcb, (void*)newpcb);
	tcp_err(newpcb, tcp_server_err);
	tcp_recv(newpcb, tcp_recv_callback);

	/* just use an integer number indicating the connection id as the
	   callback argument */
	//tcp_arg(newpcb, (void*)(UINTPTR)connection);

	/* increment for subsequent accepted connections */
	connection++;

#ifdef UART_DEBUG
	xil_printf("Number of connections: %d\r\n", connection);
#endif

	return ERR_OK;
}


int start_tcp_server_application()
{
	struct tcp_pcb *pcb, *lpcb;
	err_t err;

	/* create new TCP PCB structure */
	pcb = tcp_new_ip_type(IPADDR_TYPE_ANY);
	if (!pcb) {
#ifdef UART_DEBUG
		xil_printf("Error creating PCB. Out of Memory\n\r");
#endif
		return -1;
	}

	/* bind to specified @port */
	err = tcp_bind(pcb, IP_ANY_TYPE, TCP_SERVER_PORT);
	if (err != ERR_OK) {
#ifdef UART_DEBUG
		xil_printf("Unable to bind to port %d: err = %d\n\r", TCP_SERVER_PORT, err);
#endif
		return -2;
	}

	/* Set connection queue limit to 1 to serve
	 * one client at a time
	 * (FIX THIS, NOT WORKING RIGHT NOW)
	 */
	lpcb = tcp_listen_with_backlog(pcb, MAX_CONNECTIONS);

	if (!lpcb) {
#ifdef UART_DEBUG
		xil_printf("Out of memory while tcp_listen\n\r");
#endif
		return -3;
	}

	/* we do not need any arguments to callback functions */
	tcp_arg(lpcb, NULL);

	/* specify callback to use for incoming connections */
	tcp_accept(lpcb, tcp_accept_callback);

	return 0;
}
