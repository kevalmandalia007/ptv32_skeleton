// Whole chip with behavioural memories. A clock that writes returns junk on the read port, like the worst case of the macro.
module chip_tb (input wire clk, rst_n, input wire [7:0] ui_in, uio_in, output wire [7:0] uo_out, uio_out, uio_oe, output wire [3:0] run, output wire [31:0] unused);
    wire [23:0] a; wire [7:0] we; wire [127:0] wd, rd; genvar k;
    ptv_core core (.clk(clk), .rst_n(rst_n), .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo_out), .uio_out(uio_out), .uio_oe(uio_oe), .s_addr(a), .s_we(we), .s_wdata(wd), .s_rdata(rd));
    assign run = core.run; assign unused = 0;
    generate for (k = 0; k < 4; k = k + 1) begin : s
        reg [31:0] mem [0:63] /*verilator public_flat_rw*/; reg [31:0] q; assign rd[32*k +: 32] = q; integer i; initial for (i = 0; i < 64; i = i + 1) mem[i] = 32'hF0000BAD;
        always @(posedge clk) begin q <= we[2*k +: 2] == 0 ? mem[a[6*k +: 6]] : 32'hF000DEAD; if (we[2*k]) mem[a[6*k +: 6]][15:0] <= wd[32*k +: 16]; if (we[2*k + 1]) mem[a[6*k +: 6]][31:16] <= wd[32*k + 16 +: 16]; end
    end endgenerate
endmodule
