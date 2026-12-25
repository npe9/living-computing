// The board shell of the SYNTHESIS-ONLY F5 fit top (PimKl1Fit.bsv
// mkKl1Fit).  OURS.  Only so that nextpnr-ecp5 can place the design in the
// package: the 64-bit script word is shifted in on one pin (ftdi_txd) and
// the digest shifted out on one (ftdi_rxd).  Not a UART, not a board
// design; bsv/run_kl1_fit.sh, ref/pu/readme/f5_timing.md.
module kl1_fit_top(input wire CLK, input wire BTN1, input wire ftdi_txd,
                   output wire ftdi_rxd);
  reg [63:0] sin = 0;
  reg [63:0] sout = 0;
  reg [5:0]  n = 0;
  wire [63:0] digest;
  wire rst_n = ~BTN1;
  always @(posedge CLK) begin
    sin <= {sin[62:0], ftdi_txd};
    n <= n + 1;
    sout <= (n == 0) ? digest : {sout[62:0], 1'b0};
  end
  mkKl1Fit fit(.CLK(CLK), .RST_N(rst_n),
               .script_w(sin), .EN_script(n == 0),
               .digest(digest));
  assign ftdi_rxd = sout[63];
endmodule
