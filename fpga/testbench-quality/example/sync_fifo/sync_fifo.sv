// Synchronous FIFO, first word falls through. A push into a full FIFO and a pop from an empty one are ignored.
module sync_fifo #(parameter W = 8, parameter A = 3) (
    input  logic         clk, rst,
    input  logic         push, pop,
    input  logic [W-1:0] din,
    output logic [W-1:0] dout,
    output logic         full, empty,
    output logic [A:0]   count
);
    logic [W-1:0] mem [0:(1 << A) - 1];
    logic [A-1:0] wp, rp;
    wire do_push = push && !full;
    wire do_pop  = pop && !empty;
    assign full  = count == (1 << A);
    assign empty = count == 0;
    assign dout  = mem[rp];
    always_ff @(posedge clk) begin
        if (do_push) mem[wp] <= din;
        if (rst) begin
            wp    <= '0;
            rp    <= '0;
            count <= '0;
        end else begin
            if (do_push) wp <= wp + 1'b1;
            if (do_pop)  rp <= rp + 1'b1;
            if (do_push && !do_pop) count <= count + 1'b1;
            if (do_pop && !do_push) count <= count - 1'b1;
        end
    end
endmodule
