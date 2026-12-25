/// Mandatory file to be able to launch SVUT flow
`include "svut_h.sv"

`timescale 1 ns / 1 ps
`default_nettype none

module axicb_round_robin_testbench();

    `SVUT_SETUP

    localparam TEST_NB = 9;

    logic       aclk;
    logic       aresetn;
    logic       srst;
    logic       en;
    logic [1:0] req [TEST_NB-1:0];
    logic [1:0] grant [TEST_NB-1:0];
    integer     i;

    genvar j;
    generate
        for (j = 0; j < 4; j = j + 1) begin: GEN_LVL4
            axicb_round_robin #(
                .REQ_NB          (2),
                .NUM_PRIORITY_LVL(4),
                .PRIORITY        (j)
            ) dut (
                .aclk    (aclk),
                .aresetn (aresetn),
                .srst    (srst),
                .en      (en),
                .req     (req[j]),
                .grant   (grant[j])
            );
        end

        for (j = 0; j < 3; j = j + 1) begin: GEN_LVL3
            axicb_round_robin #(
                .REQ_NB          (2),
                .NUM_PRIORITY_LVL(3),
                .PRIORITY        (j)
            ) dut (
                .aclk    (aclk),
                .aresetn (aresetn),
                .srst    (srst),
                .en      (en),
                .req     (req[4 + j]),
                .grant   (grant[4 + j])
            );
        end

        for (j = 0; j < 2; j = j + 1) begin: GEN_LVL2
            axicb_round_robin #(
                .REQ_NB          (2),
                .NUM_PRIORITY_LVL(2),
                .PRIORITY        (j)
            ) dut (
                .aclk    (aclk),
                .aresetn (aresetn),
                .srst    (srst),
                .en      (en),
                .req     (req[7 + j]),
                .grant   (grant[7 + j])
            );
        end
    endgenerate

    initial aclk = 1'b0;

    task setup(msg="");
    begin
        aresetn = 1'b0;
        srst = 1'b0;
        en = 1'b1;
        for (i = 0; i < TEST_NB; i = i + 1) begin
            req[i] = '0;
        end
        #2;
        aresetn = 1'b1;
    end
    endtask

    task teardown(msg="");
    begin
        /// teardown() runs when a test ends
    end
    endtask

    `TEST_SUITE("ROUND ROBIN PRIORITY LEVEL WIDTH TESTSUITE")

    `UNIT_TEST("Two requesters across two, three, and four priority levels")

        for (i = 0; i < TEST_NB; i = i + 1) begin
            req[i] = 2'b11;
        end
        #1;
        for (i = 0; i < TEST_NB; i = i + 1) begin
            `ASSERT((grant[i] === 2'b01),
                    "Expected the higher-priority requester to be granted")
        end

        for (i = 0; i < TEST_NB; i = i + 1) begin
            req[i] = 2'b10;
        end
        #1;
        for (i = 0; i < TEST_NB; i = i + 1) begin
            `ASSERT((grant[i] === 2'b10),
                    "Expected the only active requester to be granted")
        end

        for (i = 0; i < TEST_NB; i = i + 1) begin
            req[i] = 2'b00;
        end
        #1;
        for (i = 0; i < TEST_NB; i = i + 1) begin
            `ASSERT((grant[i] === 2'b00),
                    "Expected no grant when there are no requests")
        end

    `UNIT_TEST_END

    `TEST_SUITE_END

endmodule
