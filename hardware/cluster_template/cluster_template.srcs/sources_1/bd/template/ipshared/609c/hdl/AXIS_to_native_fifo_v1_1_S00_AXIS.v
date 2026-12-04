`timescale 1 ns / 1 ps

module AXIS_to_native_fifo_v1_1_S00_AXIS #(
	// Users to add parameters here

	// User parameters ends
	// Do not modify the parameters beyond this line

	// AXI4Stream sink: Data Width
	parameter integer C_S_AXIS_TDATA_WIDTH	= 32
) (
	// Users to add ports here
    input fifo_full,
    output fifo_wren,
    output [C_S_AXIS_TDATA_WIDTH-1:0] fifo_write_data,
    
	// User ports ends
	// Do not modify the ports beyond this line

	// AXI4Stream sink: Clock
	input wire  S_AXIS_ACLK,
	// AXI4Stream sink: Reset
	input wire  S_AXIS_ARESETN,
	// Ready to accept data in
	output wire  S_AXIS_TREADY,
	// Data in
	input wire [C_S_AXIS_TDATA_WIDTH-1 : 0] S_AXIS_TDATA,
	// Byte qualifier
	input wire [(C_S_AXIS_TDATA_WIDTH/8)-1 : 0] S_AXIS_TSTRB,
	// Indicates boundary of last packet
	input wire  S_AXIS_TLAST,
	// Data is in valid
	input wire  S_AXIS_TVALID
);

wire  	axis_tready;
// FIFO implementation signals
genvar byte_index;     

// I/O Connections assignments
assign S_AXIS_TREADY	= axis_tready;

// AXI Streaming Sink 
// The AXIS sink is ready to accept data as long as the fifo is not full.
assign axis_tready =  ~fifo_full;


// FIFO write enable generation
assign fifo_wren = S_AXIS_TVALID && axis_tready;

// FIFO Implementation
generate 
  for(byte_index=0; byte_index<= (C_S_AXIS_TDATA_WIDTH/8-1); byte_index=byte_index+1)
  begin:FIFO_GEN
    assign fifo_write_data[(byte_index*8+7) -: 8] = S_AXIS_TDATA[(byte_index*8+7) -: 8];
  end		
endgenerate

endmodule
