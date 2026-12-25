module cmp(input [31:0] a,b, input ci, output bad); wire [31:0] s; add32 u(a,b,ci,s); assign bad = s != (a + b + {31'd0,ci}); endmodule
