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
#include "xparameters.h"
#include "netif/xadapter.h"
#include "platform.h"
#include "platform_config.h"
#include "xil_printf.h"

#include "lwip/tcp.h"
#include "xil_cache.h"

#if LWIP_DHCP==1
#include "lwip/dhcp.h"
#endif

#include "lwip/inet.h"

// Includes needed for reading board registers
#include "cluster.h"
#include "xil_io.h"

#include "platform_fs.h"
#include "config_apps.h"

/* Global variable for switch register (register8) */
u32_t sw;

/* Declaring apps functions from start_apps.c */
void start_apps();
void transfer_data();
void print_app_headers();

void tcp_fasttmr(void);
void tcp_slowtmr(void);

/* missing declaration in lwIP */
void lwip_init();

#if LWIP_IPV6==0
#if LWIP_DHCP==1
extern volatile int dhcp_timoutcntr;
err_t dhcp_start(struct netif *netif);
#endif
#endif

extern volatile int TcpFastTmrFlag;
extern volatile int TcpSlowTmrFlag;
static struct netif server_netif;
struct netif *node_netif;

void
print_ip(char *msg, ip_addr_t *ip)
{
#ifdef UART_DEBUG
	print(msg);
	xil_printf("%d.%d.%d.%d\n\r", ip4_addr1(ip), ip4_addr2(ip),
			ip4_addr3(ip), ip4_addr4(ip));
#endif
}

void
print_ip_settings(ip_addr_t *ip, ip_addr_t *mask, ip_addr_t *gw)
{
#ifdef UART_DEBUG
	print_ip("Board IP: ", ip);
	print_ip("Netmask : ", mask);
	print_ip("Gateway : ", gw);
#endif
}

static void assign_ip(ip_addr_t *ip, ip_addr_t *mask, ip_addr_t *gw)
{
	int err;

#ifdef BOARD_IP
	/* Set IP Based on given IP */
	err = inet_aton(BOARD_IP, ip);
#ifdef UART_DEBUG
	if (!err)
		xil_printf("Invalid board IP address: %d\r\n", err);
#endif
#else
	/* Set IP Based on Switches */
	IP4_ADDR(ip, 10,0,0,sw);
#endif

#ifdef UART_DEBUG
    xil_printf("Configuring IP: 10.0.0.%d\r\n", sw);
#endif

	err = inet_aton(DEFAULT_IP_MASK, mask);
#ifdef UART_DEBUG
	if (!err)
		xil_printf("Invalid default IP MASK: %d\r\n", err);
#endif

	err = inet_aton(DEFAULT_GW_ADDRESS, gw);
#ifdef UART_DEBUG
	if (!err)
		xil_printf("Invalid default gateway address: %d\r\n", err);
#endif
}

int main()
{
	/* the mac address of the board. this should be unique per board */
	unsigned char mac_ethernet_address[] =
	{ 0x00, 0x0a, 0x35, 0x00, 0x00, 0xFF };

	// reading switches, this is used to configure the last byte of the MAC and IP
	// make sure the register configurations are different for each FPGA!!
	sw = read_setting_reg(SWITCHES) & 0x000000FF;

    mac_ethernet_address[5] = sw;

	node_netif = &server_netif;

	init_platform();

	lwip_init();

	/* Add network interface to the netif_list, and set it as default */
	if (!xemac_add(node_netif, NULL, NULL, NULL, mac_ethernet_address, PLATFORM_EMAC_BASEADDR))
	{
#ifdef UART_DEBUG
		xil_printf("Error adding N/W interface\r\n");
#endif
		return -1;
	}

	netif_set_default(node_netif);

	/* specify that the network if is up */
	netif_set_up(node_netif);

	/* now enable interrupts */
	platform_enable_interrupts();


#if (LWIP_DHCP==1)
	/* Create a new DHCP client for this interface.
	 * Note: you must call dhcp_fine_tmr() and dhcp_coarse_tmr() at
	 * the predefined regular intervals after starting the client.
	 */
	dhcp_start(node_netif);
	dhcp_timoutcntr = 1;
	while (((node_netif->ip_addr.addr) == 0) && (dhcp_timoutcntr > 0))
		xemacif_input(node_netif);

	if (dhcp_timoutcntr <= 0)
	{
		if ((node_netif->ip_addr.addr) == 0)
		{
			//xil_printf("ERROR: DHCP request timed out\r\n"); // We expect it to timeout, there is no DHCP Server
			assign_ip(&(node_netif->ip_addr), &(node_netif->netmask), &(node_netif->gw));
		}
	}

	/* print IP address, netmask and gateway */
#else
	assign_ip(&(node_netif->ip_addr), &(node_netif->netmask), &(node_netif->gw));
#endif

#ifdef UART_DEBUG
	xil_printf("\n\n----------------------------------------\n\n\r");
	xil_printf("The board register configuration is: %u\n\r", sw);
    xil_printf("Configured MAC: %02x.%02x.%02x.%02x.%02x.%02x\n\r",
    		mac_ethernet_address[0],
    		mac_ethernet_address[1],
			mac_ethernet_address[2],
			mac_ethernet_address[3],
			mac_ethernet_address[4],
			mac_ethernet_address[5]);
	print_ip_settings(&(node_netif->ip_addr), &(node_netif->netmask), &(node_netif->gw));
	xil_printf("\r\n");
#endif

	/* Start applications*/
	start_apps();

	/* Print applications headers*/
	print_app_headers();

	/* receive and process packets */
	while (1) {
		if (TcpFastTmrFlag) {
			tcp_fasttmr();
			TcpFastTmrFlag = 0;
		}
		if (TcpSlowTmrFlag) {
			tcp_slowtmr();
			TcpSlowTmrFlag = 0;
		}
		xemacif_input(node_netif);
		transfer_data();
	}

	/* never reached */
	cleanup_platform();

	return 0;
}
