module cmp(input [4:0] n, output bad); wire [5:0] nn = (n == 0) ? 6'd32 : {1'b0, n};
wire [31:0] m1 = (nn == 32) ? 32'hFFFFFFFF : ((32'd1 << nn) - 1), m2 = ~(nn[5] ? 32'd0 : 32'hFFFFFFFF << nn[4:0]); assign bad = m1 != m2; endmodule
