// Example plain deck: title, problem with a shape figure, a loop diagram, a before/after pair, thank you.
// Run: npm install pptxgenjs (once, in a scratch dir), then
//      NODE_PATH=$PWD/node_modules node example_deck.js out.pptx
const pptxgen = require("pptxgenjs");
const { make } = require(require("path").join(__dirname, "helpers.js"));

const out = process.argv[2] || "example.pptx";
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";               // 10 x 5.625 in
const h = make(pres);
const C = { A: "4472C4", B: "70AD47", C: "7030A0", D: "ED7D31", E: "00B0F0" };

h.titleSlide("Balancing Jobs Across Servers", "Problem and proposed approach");

// Problem: bullets on the left, a labelled grid on the right.
{
  const s = pres.addSlide();
  h.title(s, "Problem");
  h.bullets(s, [
    "Five kinds of jobs run on six servers.",
    "A server can hold the data of at most three kinds.",
    "Goal: no server runs more than three kinds.",
  ], { x: 0.5, y: 1.2, w: 4.5, h: 2.8, fontSize: 14 });
  h.cellGrid(s, 5.3, 1.3, 1.3, 1.4, 0.1, [
    { col: 0, row: 0, items: [["A", C.A], ["B", C.B]], label: "2 kinds" },
    { col: 1, row: 0, items: [["A", C.A], ["B", C.B], ["C", C.C], ["D", C.D]], label: "4 kinds (too many)", bad: true },
    { col: 2, row: 0, items: [["D", C.D], ["E", C.E]], label: "2 kinds" },
    { col: 0, row: 1, items: [["A", C.A]], label: "1 kind" },
    { col: 1, row: 1, items: [["B", C.B], ["C", C.C], ["E", C.E]], label: "3 kinds" },
    { col: 2, row: 1, items: [["E", C.E], ["A", C.A]], label: "2 kinds" },
  ]);
  h.caption(s, "Each letter is one kind of job. Server R2 has one too many.", 5.3, 4.3, 4.2);
}

// Loop diagram: boxes, arrows, a dashed return path, a branch to "done", short bullets.
{
  const s = pres.addSlide();
  h.title(s, "Approach: move one kind at a time");
  const y = 1.55, bh = 0.8;
  const steps = [[0.5, 1.3, "Read\njob list"], [2.2, 1.4, "Assign"], [4.0, 1.6, "Check kinds\nper server"],
                 [6.0, 1.7, "Close full\nservers"], [8.1, 1.4, "Update\nrules"]];
  steps.forEach(([x, w, label], i) => {
    h.box(s, label, x, y, w, bh);
    if (i < steps.length - 1) h.arrow(s, x + w + 0.05, y + bh / 2, steps[i + 1][0] - (x + w) - 0.1, 0);
  });
  h.returnPath(s, 2.9, 8.8, y, 1.15);
  h.arrow(s, 4.8, y + bh, 0, 0.35);
  h.box(s, "All servers fine: done", 3.85, 2.7, 1.9, 0.45, { fontSize: 11 });
  h.bullets(s, [
    "A full server is closed to new kinds.",
    "Jobs that no longer fit are assigned again elsewhere.",
    "Rules are only added, so the loop ends.",
  ], { x: 0.5, y: 3.45, w: 9.0, h: 1.6, fontSize: 14, paraSpaceAfter: 6 });
}

// Before/after: the same figure twice with an arrow between.
{
  const s = pres.addSlide();
  h.title(s, "Example: closing one server");
  const cw = 1.25, ch = 1.3, gap = 0.08, gy = 1.4;
  h.text(s, "Before: R2 runs four kinds", { x: 0.5, y: 1.05, w: 3.95, h: 0.3, fontSize: 11, bold: true });
  h.cellGrid(s, 0.5, gy, cw, ch, gap, [
    { col: 0, row: 0, items: [["A", C.A]], label: "1 kind" },
    { col: 1, row: 0, items: [["A", C.A], ["B", C.B], ["C", C.C], ["D", C.D]], label: "4 kinds (too many)", bad: true },
    { col: 2, row: 0, items: [["D", C.D]], label: "1 kind" },
  ]);
  h.arrow(s, 4.6, gy + ch / 2, 0.8, 0, { line: { color: h.LINE, width: 1.5, endArrowType: "triangle" } });
  h.text(s, "close R2,\nassign again", { x: 4.45, y: gy + ch / 2 - 0.55, w: 1.1, h: 0.45, fontSize: 9, color: h.GRAY, align: "center" });
  h.text(s, "After: R2 keeps A, B, C", { x: 5.55, y: 1.05, w: 3.95, h: 0.3, fontSize: 11, bold: true });
  h.cellGrid(s, 5.55, gy, cw, ch, gap, [
    { col: 0, row: 0, items: [["A", C.A]], label: "1 kind" },
    { col: 1, row: 0, items: [["A", C.A], ["B", C.B], ["C", C.C]], label: "closed: A B C", strong: true },
    { col: 2, row: 0, items: [["D", C.D]], label: "1 kind, more jobs" },
  ]);
  h.bullets(s, [
    "D has the fewest jobs on R2, so it moves.",
    "Its jobs go to R3, which already has the data.",
  ], { x: 0.5, y: 3.1, w: 9.0, h: 1.0, fontSize: 12.5, paraSpaceAfter: 4 });
  h.table(s, [["Kind", "Jobs on R2", "Decision"], ["A", 100, "keep"], ["B", 80, "keep"], ["D", 3, "move"]],
          0.5, 4.1, 4.0, [1.0, 1.7, 1.3]);
}

h.thankYou();
pres.writeFile({ fileName: out }).then(() => console.log("wrote", out));
