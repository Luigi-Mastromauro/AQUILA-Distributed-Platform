`timescale 1 ns / 1 ps

module native_fifo_to_AXIS_Master_v1_0 #(
    // Parameters of Axi Master Bus Interface M00_AXIS
	parameter integer C_M00_AXIS_TDATA_WIDTH	= 32
) (
	// Programmable Logic side FIFO Interface Ports
    output FIFO_WRITE_0_full,
    input [C_M00_AXIS_TDATA_WIDTH-1:0] FIFO_WRITE_0_wr_data,
    input FIFO_WRITE_0_wr_en,
    input FIFO_WRITE_0_wr_clk,
    output FIFO_WRITE_0_wr_ack,

    input [31:0] packet_size, // Packet size in 32-bit words

	// Ports of Axi Master Bus Interface M00_AXIS
	input wire  m00_axis_aclk,
	input wire  m00_axis_aresetn,
	output wire  m00_axis_tvalid,
	output wire [C_M00_AXIS_TDATA_WIDTH-1 : 0] m00_axis_tdata,
	output wire [(C_M00_AXIS_TDATA_WIDTH/8)-1 : 0] m00_axis_tstrb,
	output wire  m00_axis_tlast,
	input wire  m00_axis_tready
);
	
wire fifo_rden;
wire [C_M00_AXIS_TDATA_WIDTH-1:0] fifo_rd_data;
wire fifo_empty;
wire fifo_rd_valid;
	
	
// Instantiation of Axi Bus Interface M00_AXIS
native_fifo_to_AXIS_v1_0_M00_AXIS # ( 
	.C_M_AXIS_TDATA_WIDTH(C_M00_AXIS_TDATA_WIDTH)
) native_fifo_to_AXIS_Master_v1_0_M00_AXIS_inst (
    .fifo_rden(fifo_rden),
    .fifo_rd_data(fifo_rd_data),
    .fifo_empty(fifo_empty),
    .fifo_rd_valid(fifo_rd_valid),
    .packet_size(packet_size),
	.M_AXIS_ACLK(m00_axis_aclk),
	.M_AXIS_ARESETN(m00_axis_aresetn),
	.M_AXIS_TVALID(m00_axis_tvalid),
	.M_AXIS_TDATA(m00_axis_tdata),
	.M_AXIS_TSTRB(m00_axis_tstrb),
	.M_AXIS_TLAST(m00_axis_tlast),
	.M_AXIS_TREADY(m00_axis_tready)
);

native_fallthrough_fifo_wrapper fifo_inst (
    .FIFO_READ_0_empty(fifo_empty),
    .FIFO_READ_0_rd_data(fifo_rd_data),
    .FIFO_READ_0_rd_en(fifo_rden),
    .FIFO_WRITE_0_full(FIFO_WRITE_0_full),
    .FIFO_WRITE_0_wr_data(FIFO_WRITE_0_wr_data),
    .FIFO_WRITE_0_wr_en(FIFO_WRITE_0_wr_en),
    .rd_clk_0(m00_axis_aclk),
    .rst_0(~m00_axis_aresetn),
    .valid_0(fifo_rd_valid),
    .wr_ack_0(FIFO_WRITE_0_wr_ack),
    .wr_clk_0(FIFO_WRITE_0_wr_clk)
);

endmodule
