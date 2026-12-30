// Queue model compared on every clock; full, empty, simultaneous push and pop, and one-clock resets at random times are counted.
module tb_strong;
    logic clk = 0, rst = 1, push = 0, pop = 0, full, empty;
    logic [7:0] din = 0, dout;
    logic [3:0] count;
    logic [7:0] model [$];
    int errors = 0, n_full = 0, n_empty = 0, n_both = 0, n_rst = 0, bias;
    bit dp, dq;
    sync_fifo dut (.*);
    always #5 clk = ~clk;
    task check;
        if (count !== 4'(model.size()) || full !== (model.size() == 8) || empty !== (model.size() == 0) ||
            (model.size() > 0 && dout !== model[0])) begin
            errors++;
            $display("ERROR at %0t: count %0d, model %0d", $time, count, model.size());
        end
    endtask
    initial begin
        @(negedge clk);
        for (int i = 0; i < 20000 && errors < 20; i++) begin
            if (i % 50 == 0) bias = $urandom_range(1, 9);
            push = $urandom_range(0, 9) < bias; pop = $urandom_range(0, 9) >= bias;
            if ($urandom_range(0, 3) == 0) begin push = 1; pop = 1; end
            rst = i == 0 || $urandom_range(0, 99) == 0; din = 8'($urandom);
            @(posedge clk);
            if (rst) begin model.delete(); n_rst++; end
            else begin
                dp = push && model.size() < 8; dq = pop && model.size() > 0;
                if (push && model.size() == 8) n_full++;
                if (pop && model.size() == 0) n_empty++;
                if (dp && dq) n_both++;
                if (dq) void'(model.pop_front());
                if (dp) model.push_back(din);
            end
            @(negedge clk); check;
        end
        if (n_full < 50 || n_empty < 50 || n_both < 50 || n_rst < 50) begin errors++; $display("ERROR coverage"); end
        if (errors == 0) $display("PASS"); else $display("FAIL");
        $finish;
    end
endmodule
