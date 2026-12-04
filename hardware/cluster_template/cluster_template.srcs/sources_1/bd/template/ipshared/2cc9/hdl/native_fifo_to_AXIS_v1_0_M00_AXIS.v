`timescale 1 ns / 1 ps

module native_fifo_to_AXIS_v1_0_M00_AXIS #(
	// Width of S_AXIS address bus. The slave accepts the read and write addresses of width C_M_AXIS_TDATA_WIDTH.
	parameter integer C_M_AXIS_TDATA_WIDTH	= 32
) (
    output fifo_rden,
    input [C_M_AXIS_TDATA_WIDTH-1:0] fifo_rd_data,
    input fifo_empty,
    input fifo_rd_valid,
    input [31:0] packet_size, // Packet size in 32-bit words

	// Global ports
	input wire  M_AXIS_ACLK,
	// 
	input wire  M_AXIS_ARESETN,
	// Master Stream Ports. TVALID indicates that the master is driving a valid transfer, A transfer takes place when both TVALID and TREADY are asserted. 
	output wire  M_AXIS_TVALID,
	// TDATA is the primary payload that is used to provide the data that is passing across the interface from the master.
	output wire [C_M_AXIS_TDATA_WIDTH-1 : 0] M_AXIS_TDATA,
	// TSTRB is the byte qualifier that indicates whether the content of the associated byte of TDATA is processed as a data byte or a position byte.
	output wire [(C_M_AXIS_TDATA_WIDTH/8)-1 : 0] M_AXIS_TSTRB,
	// TLAST indicates the boundary of a packet.
	output wire  M_AXIS_TLAST,
	// TREADY indicates that the slave can accept a transfer in the current cycle.
	input wire  M_AXIS_TREADY
);                                                                         

reg [31:0] packet_counter;

//Last of the streaming data 
wire  	axis_tlast;
//Last of the streaming data delayed by one clock cycle
reg  	axis_tlast_delay;

assign M_AXIS_TVALID	= M_AXIS_TREADY & fifo_rd_valid & ~fifo_empty;

assign M_AXIS_TDATA	= fifo_rd_data;
assign M_AXIS_TLAST	= axis_tlast;
assign M_AXIS_TSTRB	= {(C_M_AXIS_TDATA_WIDTH/8){1'b1}};

// AXI tlast generation                                                             
assign axis_tlast = (packet_counter == packet_size);                                
                                   
//FIFO read enable generation 
assign fifo_rden = M_AXIS_TREADY && ~fifo_empty;
                                                                      
// Delay the axis_tvalid and axis_tlast signal by one clock cycle                              
// to match the latency of M_AXIS_TDATA                                                        
always @(posedge M_AXIS_ACLK) begin                                                                                          
    if (!M_AXIS_ARESETN) begin                                                                                      
        axis_tlast_delay <= 1'b0;                                                                
    end                                                                                        
    else begin                                                                                      
        axis_tlast_delay <= axis_tlast;                                                          
    end                                                                                        
end                                                                                            

// packet_counter
always@(posedge M_AXIS_ACLK) begin                                                                            
    if(!M_AXIS_ARESETN) begin                                                          
        packet_counter <= 1;
    end
    else if (M_AXIS_TVALID) begin
        if (packet_counter < packet_size) begin                                                                      
            packet_counter <= packet_counter + 1;
        end                                                                        
        else if (packet_counter == packet_size) begin
            packet_counter <= 1;
        end
    end                                                                        
end

endmodule
