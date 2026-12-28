// Program memories of a pair of engines (0-1 or 2-3). A stopped engine lends its memory: the other sees it as words 64-127 (D51).
// The owner of a memory is chosen by its run bit, a flop, so the late next address of one engine never steers the other's memory.
// Stopped: the host writes, otherwise the neighbour has the port. The host wins; "clash" reports whoever was hit.
`default_nettype none
module ptv_mempair (
    input  wire        clk, rst_n,
    input  wire [1:0]  run, halted,         // a halted engine uses no memory: what address its last, illegal word computed is no clash
    input  wire [13:0] addr,                // per engine: [6] neighbour's memory
    input  wire [3:0]  we,
    input  wire [63:0] wdata,
    output wire [63:0] rdata,
    input  wire [1:0]  h_we,
    input  wire [5:0]  h_addr,
    input  wire [31:0] h_data,
    output wire        clash,
    // two 64 x 32 single-port memories
    output wire [11:0] s_addr,
    output wire [3:0]  s_we,
    output wire [63:0] s_wdata,
    input  wire [63:0] s_rdata
);
    reg  [1:0] far, h_was;                  // last access of the engine was to the neighbour; the host wrote in the last clock
    wire [1:0] bad;
    genvar m;
    generate for (m = 0; m < 2; m = m + 1) begin : k
        localparam N = 1 - m;
        assign s_addr[6*m +: 6]   = run[m] ? addr[7*m +: 6]   : h_we[m] ? h_addr : addr[7*N +: 6];
        assign s_wdata[32*m +: 32] = run[m] ? wdata[32*m +: 32] : h_we[m] ? h_data : wdata[32*N +: 32];
        assign s_we[2*m +: 2]     = run[m] ? we[2*m +: 2] & {2{!addr[7*m + 6]}} : {2{h_we[m]}} | (we[2*N +: 2] & {2{addr[7*N + 6]}});
        assign rdata[32*m +: 32]  = far[m] ? s_rdata[32*N +: 32] : s_rdata[32*m +: 32];
        assign bad[m] = (h_was[m] & (run[m] | far[N])) | (far[m] & run[N] & !halted[m]);
    end endgenerate
    assign clash = |bad;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin far <= 2'd0; h_was <= 2'd0; end
        else begin far <= {addr[13], addr[6]}; h_was <= h_we; end
endmodule
`default_nettype wire
