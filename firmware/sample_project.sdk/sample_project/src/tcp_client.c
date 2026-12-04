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
#include "lwip/tcp.h"
#include "lwip/inet.h"
#include "xil_printf.h"

#include "myserver_utils.h"
#include "platform.h"


static char send_buf[BUFFER_SIZE];
static struct tcp_pcb *c_pcb;

/** Close a tcp session */
static void tcp_client_close(struct tcp_pcb *pcb)
{
	err_t err;

	if (pcb != NULL) {
		tcp_sent(pcb, NULL);
		tcp_err(pcb, NULL);
		err = tcp_close(pcb);
		if (err != ERR_OK) {
			/* Free memory with abort */
			tcp_abort(pcb);
		}
	}
}

/** Error callback, tcp session aborted */
static void tcp_client_err(void *arg, err_t err)
{
#ifdef UART_DEBUG
	xil_printf("I'm inside tcp_client_err\n\r");
	xil_printf("Error value is %d\r\n", err);
#endif
	LWIP_UNUSED_ARG(err);
	tcp_client_close(c_pcb);
	c_pcb = NULL;
#ifdef UART_DEBUG
	xil_printf("TCP connection aborted\n\r");
#endif
}

/** TCP connected callback (active connection), send data now */
static err_t tcp_client_connected(void *arg, struct tcp_pcb *tpcb, err_t err)
{
#ifdef UART_DEBUG
	xil_printf("I'm inside tcp_client_connected\n\r");
	xil_printf("Error value is %d\r\n", err);
#endif
	if (err != ERR_OK) {
		tcp_client_close(tpcb);
#ifdef UART_DEBUG
		xil_printf("Connection error\n\r");
#endif
		return err;
	}
	/* store state */
	c_pcb = tpcb;

	/* set callback values & functions */
	tcp_arg(c_pcb, NULL);
	//tcp_sent(c_pcb, tcp_client_sent);
	tcp_err(c_pcb, tcp_client_err);

	//while (tcp_sndbuf(c_pcb) > TCP_SEND_BUFSIZE) {
		err = tcp_write(c_pcb, send_buf, strlen(send_buf), 1);
		if (err != ERR_OK)
		{
#ifdef UART_DEBUG
			xil_printf("TCP client: Error on tcp_write: %d\r\n", err);
#endif
			tcp_client_close(c_pcb);
			return err;
		}

		err = tcp_output(c_pcb);
		if (err != ERR_OK) {
#ifdef UART_DEBUG
			xil_printf("TCP client: Error on tcp_output: %d\r\n", err);
#endif
			tcp_client_close(c_pcb);
			return err;
		}
	//}

	tcp_client_close(c_pcb);

	/* initiate data transfer */
	return ERR_OK;
}

void tcp_send_message(char *message, char *dst_ip  , uint16_t dst_port)
{
#ifdef UART_DEBUG
	xil_printf("I'm inside tcp_client_setup\n\r");
#endif
	err_t err;
	struct tcp_pcb* pcb;
	ip_addr_t remote_addr;

	//copy message to the send_buf
	strncpy(send_buf, message, BUFFER_SIZE);

	err = inet_aton(dst_ip, &remote_addr);

	if (!err) {
#ifdef UART_DEBUG
		xil_printf("Invalid Server IP address: %d\r\n", err);
#endif
		return;
	}

	/* Create Client PCB */
	pcb = tcp_new_ip_type(IPADDR_TYPE_ANY);
	if (!pcb) {
#ifdef UART_DEBUG
		xil_printf("Error in PCB creation. out of memory\r\n");
#endif
		return;
	}

	tcp_err(pcb, tcp_client_err);

	err = tcp_connect(pcb, &remote_addr, dst_port, tcp_client_connected);
#ifdef UART_DEBUG
	xil_printf("Error value is %d\r\n", err);
#endif

	if (err) {
#ifdef UART_DEBUG
		xil_printf("Error on tcp_connect: %d\r\n", err);
#endif
		tcp_client_close(pcb);
		return;
	}
}
