// Fast stand-in for the IHP macro in Verilator runs. A clock that writes returns junk on the read port: worse than the macro, which keeps its output.
module RM_IHPSG13_1P_64x16_c2 (input wire A_CLK, A_MEN, A_WEN, A_REN, input wire [5:0] A_ADDR, input wire [15:0] A_DIN, input wire A_DLY, output reg [15:0] A_DOUT);
    reg [15:0] mem [0:63] /*verilator public_flat_rw*/;
    always @(posedge A_CLK) if (A_MEN) begin A_DOUT <= A_REN ? mem[A_ADDR] : 16'hDEAD; if (A_WEN) mem[A_ADDR] <= A_DIN; end
endmodule
