// A testbench that looks reasonable and misses a lot: never full, one reset, flags not compared.
module tb_weak;
    logic clk = 0, rst = 1, push = 0, pop = 0, full, empty;
    logic [7:0] din = 0, dout;
    logic [3:0] count;
    int errors = 0;
    sync_fifo dut (.*);
    always #5 clk = ~clk;
    initial begin
        repeat (3) @(negedge clk);
        rst = 0;
        for (int i = 0; i < 5; i++) begin push = 1; din = 8'(i * 7 + 1); @(negedge clk); end
        push = 0;
        for (int i = 0; i < 5; i++) begin
            if (dout !== 8'(i * 7 + 1)) begin errors++; $display("ERROR word %0d: %h", i, dout); end
            pop = 1; @(negedge clk);
        end
        if (errors == 0) $display("PASS"); else $display("FAIL");
        $finish;
    end
endmodule
