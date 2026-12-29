    // CRC unit against the textbook bit-serial CRC: data bit k meets the CRC in clock k after the feed.
    // The unit XORs the whole field in at once, so at any time   crc = serial CRC ^ data bits still to come
    reg up = 0; always @(posedge clk) begin up <= 1; assume (rst_n == up); assume (!(busy && (feed | load | preset | poly_we))); assume (feed + load + preset + poly_we <= 1); end
    reg [31:0] c = 0, d = 0; reg [5:0] left = 0;
    wire [5:0] nn = n == 0 ? 6'd32 : {1'b0, n}, ll = feed ? nn : left; wire [31:0] dd = feed ? data : d;
    integer k; reg [31:0] w; always @* for (k = 0; k < 32; k = k + 1) w[k] = (poly >> k) != 0;
    always @(posedge clk) begin
        if (feed) assume (nn == 32 || (data >> nn) == 0);       // fields come masked: proven in p_datapath
        if (!rst_n) begin c <= 0; d <= 0; left <= 0; end
        else begin
            if (ll != 0) begin c <= {1'b0, c[31:1]} ^ (poly & {32{c[0] ^ dd[0]}}); d <= dd >> 1; left <= ll - 1; end
            else if (load) c <= wdata;
            else if (preset) c <= ones ? w : 32'd0;
            if (up) begin
                assert (busy == (left != 0)); assert (crc == (c ^ d)); assert (left < 32); assert ((d >> left) == 0);
                assert (cnt == (left == 31 ? 5'd31 : 5'd30 - left[4:0]));
            end
        end
    end
