`timescale 1 ps / 1 ps

module template_top ( 
  DDR_addr,
  DDR_ba,
  DDR_cas_n,
  DDR_ck_n,
  DDR_ck_p,
  DDR_cke,
  DDR_cs_n,
  DDR_dm,
  DDR_dq,
  DDR_dqs_n,
  DDR_dqs_p,
  DDR_odt,
  DDR_ras_n,
  DDR_reset_n,
  DDR_we_n,
  FIXED_IO_ddr_vrn,
  FIXED_IO_ddr_vrp,
  FIXED_IO_mio,
  FIXED_IO_ps_clk,
  FIXED_IO_ps_porb,
  FIXED_IO_ps_srstb,
  // User I/O
  SW,
  LD
);

inout [14:0]DDR_addr;
inout [2:0]DDR_ba;
inout DDR_cas_n;
inout DDR_ck_n;
inout DDR_ck_p;
inout DDR_cke;
inout DDR_cs_n;
inout [3:0]DDR_dm;
inout [31:0]DDR_dq;
inout [3:0]DDR_dqs_n;
inout [3:0]DDR_dqs_p;
inout DDR_odt;
inout DDR_ras_n;
inout DDR_reset_n;
inout DDR_we_n;
inout FIXED_IO_ddr_vrn;
inout FIXED_IO_ddr_vrp;
inout [53:0]FIXED_IO_mio;
inout FIXED_IO_ps_clk;
inout FIXED_IO_ps_porb;
inout FIXED_IO_ps_srstb;

// Zedboard switch inputs
input [7:0] SW;
// Zedboard red LED outputs
output [7:0] LD;

// Default Zedobard output ports
wire [14:0]DDR_addr;
wire [2:0]DDR_ba;
wire DDR_cas_n;
wire DDR_ck_n;
wire DDR_ck_p;
wire DDR_cke;
wire DDR_cs_n;
wire [3:0]DDR_dm;
wire [31:0]DDR_dq;
wire [3:0]DDR_dqs_n;
wire [3:0]DDR_dqs_p;
wire DDR_odt;
wire DDR_ras_n;
wire DDR_reset_n;
wire DDR_we_n;
wire FIXED_IO_ddr_vrn;
wire FIXED_IO_ddr_vrp;
wire [53:0]FIXED_IO_mio;
wire FIXED_IO_ps_clk;
wire FIXED_IO_ps_porb;
wire FIXED_IO_ps_srstb;
// Clock and reset output from PS to PL
// Use these in your design. Change clock
// frequency in Vivado block diagram.
wire pl_clock;
wire pl_reset;

// FIFO Interface PS->PL
wire pl_fifo_empty;
wire [31:0]pl_fifo_rd_data;
wire pl_fifo_rd_rq;
wire pl_fifo_rd_valid;

// FIFO Interface PL->PS
wire pl_fifo_full;
wire [31:0]pl_fifo_wr_data;
wire pl_fifo_wr_rq;
wire pl_fifo_wr_ack;  // Not needed in loopback

// Status registers Writable in Processing System (PS)
// Read-only in Programmable Logic (PL)
wire [31:0] reg0_ps_wr;
wire [31:0] reg1_ps_wr;
wire [31:0] reg2_ps_wr;
wire [31:0] reg3_ps_wr;
wire [31:0] reg4_ps_wr;
wire [31:0] reg5_ps_wr;
wire [31:0] reg6_ps_wr;
wire [31:0] reg7_ps_wr;
// Status registers writabel in programmable logic
// Read-only in processing system
wire [31:0] reg8_pl_wr;
wire [31:0] reg9_pl_wr;
wire [31:0] reg10_pl_wr;
wire [31:0] reg11_pl_wr;
wire [31:0] reg12_pl_wr;
wire [31:0] reg13_pl_wr;
wire [31:0] reg14_pl_wr;
wire [31:0] reg15_pl_wr;



// Assign PL Writable Registers
assign reg8_pl_wr = { 24'd0, SW};  // Switches
assign reg9_pl_wr = 32'd32;        // DMA Packet Size (in 32-bit words)
                                   // 32, 40, and 48 have been successfully
                                   // tested with the fifo loopback.
assign reg10_pl_wr = 32'h0000000F; // LEDs 4-7
assign reg11_pl_wr = 32'd0;
assign reg12_pl_wr = 32'd0;
assign reg13_pl_wr = 32'd0;
assign reg14_pl_wr = 32'd0;
assign reg15_pl_wr = 32'd0;

// Assign LEDs
assign LD[0] = reg0_ps_wr[0];
assign LD[1] = reg0_ps_wr[1];
assign LD[2] = reg0_ps_wr[2];
assign LD[3] = reg0_ps_wr[3];
assign LD[4] = reg10_pl_wr[0];
assign LD[5] = reg10_pl_wr[1];
assign LD[6] = reg10_pl_wr[2];
assign LD[7] = reg10_pl_wr[3];

template template_inst (
  // Default Zedboard Output signals
  .DDR_addr(DDR_addr),
  .DDR_ba(DDR_ba),
  .DDR_cas_n(DDR_cas_n),
  .DDR_ck_n(DDR_ck_n),
  .DDR_ck_p(DDR_ck_p),
  .DDR_cke(DDR_cke),
  .DDR_cs_n(DDR_cs_n),
  .DDR_dm(DDR_dm),
  .DDR_dq(DDR_dq),
  .DDR_dqs_n(DDR_dqs_n),
  .DDR_dqs_p(DDR_dqs_p),
  .DDR_odt(DDR_odt),
  .DDR_ras_n(DDR_ras_n),
  .DDR_reset_n(DDR_reset_n),
  .DDR_we_n(DDR_we_n),
  .FIXED_IO_ddr_vrn(FIXED_IO_ddr_vrn),
  .FIXED_IO_ddr_vrp(FIXED_IO_ddr_vrp),
  .FIXED_IO_mio(FIXED_IO_mio),
  .FIXED_IO_ps_clk(FIXED_IO_ps_clk),
  .FIXED_IO_ps_porb(FIXED_IO_ps_porb),
  .FIXED_IO_ps_srstb(FIXED_IO_ps_srstb),
  // Clock and reset output from PS to PL
  // Use these in your design. Change clock
  // frequency in Vivado block diagram.
  .pl_clock(pl_clock),
  .pl_reset(pl_reset),
  // FIFO Interface PS->PL
  .pl_fifo_empty(pl_fifo_empty),
  .pl_fifo_full(pl_fifo_full),
  .pl_fifo_rd_data(pl_fifo_rd_data),
  .pl_fifo_rd_rq(pl_fifo_rd_rq),
  .pl_fifo_rd_valid(pl_fifo_rd_valid),
  // FIFO Interface PL->PS
  .pl_fifo_wr_data(pl_fifo_wr_data),
  .pl_fifo_wr_rq(pl_fifo_wr_rq),
  .pl_fifo_wr_ack(pl_fifo_wr_ack), // Not needed in loopback
  // Status registers Writable in Processing System (PS)
  // Read-only in Programmable Logic (PL)
  .reg0_ps_wr(reg0_ps_wr),
  .reg1_ps_wr(reg1_ps_wr),
  .reg2_ps_wr(reg2_ps_wr),
  .reg3_ps_wr(reg3_ps_wr),
  .reg4_ps_wr(reg4_ps_wr),
  .reg5_ps_wr(reg5_ps_wr),
  .reg6_ps_wr(reg6_ps_wr),
  .reg7_ps_wr(reg7_ps_wr),
  // Status registers writabel in programmable logic
  // Read-only in processing system
  .reg8_pl_wr(reg8_pl_wr),
  .reg9_pl_wr(reg9_pl_wr),
  .reg10_pl_wr(reg10_pl_wr),
  .reg11_pl_wr(reg11_pl_wr),
  .reg12_pl_wr(reg12_pl_wr),
  .reg13_pl_wr(reg13_pl_wr),
  .reg14_pl_wr(reg14_pl_wr),
  .reg15_pl_wr(reg15_pl_wr)
);


fifo_loopback #(
  .DATA_WIDTH(32)
) loopback_inst (
  .clock(pl_clock),
  .reset(pl_reset),

  .fifo_rd_rq(pl_fifo_rd_rq),
  .fifo_rd_data(pl_fifo_rd_data),
  .fifo_empty(pl_fifo_empty),
  .fifo_rd_valid(pl_fifo_rd_valid),

  .fifo_wr_rq(pl_fifo_wr_rq),
  .fifo_wr_data(pl_fifo_wr_data),
  .fifo_full(pl_fifo_full),
  .fifo_wr_ack(pl_fifo_wr_ack)
);


endmodule
