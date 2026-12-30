// Plain-slide helpers for pptxgenjs. Pass the presentation instance; nothing here requires pptxgenjs.
// Units are inches except font sizes (points) and text insets (points).
const FONT = "Arial";
const BLACK = "000000", GRAY = "666666", LINE = "000000", RED = "C00000";

function make(pres) {
  const text = (slide, str, o) =>
    slide.addText(str, Object.assign({ fontFace: FONT, color: BLACK, isTextBox: true, margin: 0 }, o));

  const title = (slide, str) =>
    text(slide, str, { x: 0.5, y: 0.3, w: 9.0, h: 0.6, fontSize: 28, bold: true, valign: "middle" });

  // items: strings; one bullet per sentence.
  const bullets = (slide, items, o) =>
    slide.addText(
      items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
      Object.assign({ fontFace: FONT, color: BLACK, fontSize: 15, isTextBox: true, margin: 0,
                      paraSpaceAfter: 8, valign: "top" }, o));

  // White box with a 1pt outline and centred text; use for flow steps.
  const box = (slide, str, x, y, w, h, o) =>
    slide.addText(str, Object.assign({
      shape: pres.ShapeType.rect, x, y, w, h, fill: { color: "FFFFFF" }, line: { color: LINE, width: 1 },
      fontFace: FONT, fontSize: 12, color: BLACK, align: "center", valign: "middle", isTextBox: true, margin: 4,
    }, o));

  const line = (slide, x, y, w, h, o) =>
    slide.addShape(pres.ShapeType.line, Object.assign({ x, y, w, h, line: { color: LINE, width: 1 } }, o));

  const arrow = (slide, x, y, w, h, o) =>
    line(slide, x, y, w, h, Object.assign({ line: { color: LINE, width: 1, endArrowType: "triangle" } }, o));

  // Dashed path that returns from (x2, y) up to yTop, left to x1, and down onto the first box.
  const returnPath = (slide, x1, x2, y, yTop) => {
    const dash = { color: LINE, width: 1, dashType: "dash" };
    line(slide, x2, yTop, 0, y - yTop, { line: dash });
    line(slide, x1, yTop, x2 - x1, 0, { line: dash });
    arrow(slide, x1, yTop, 0, y - yTop, { line: Object.assign({ endArrowType: "triangle" }, dash) });
  };

  // Coloured circle with a letter inside; colour is a hex string without '#'.
  const marker = (slide, letter, color, x, y, d = 0.3) => {
    slide.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color }, line: { color } });
    text(slide, letter, { x, y, w: d, h: d, fontSize: 9, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
  };

  // Grid of labelled cells. cells: [{col, row, items: [[letter, color], ...], label, bad, strong}].
  // Items are laid out three per row inside the cell; `bad` draws a red outline, `strong` a thick one.
  const cellGrid = (slide, gx, gy, cw, ch, gap, cells, names = true) => {
    for (const c of cells) {
      const x = gx + c.col * (cw + gap), y = gy + c.row * (ch + gap);
      slide.addShape(pres.ShapeType.rect, { x, y, w: cw, h: ch, fill: { color: "FFFFFF" },
        line: { color: c.bad ? RED : LINE, width: c.bad ? 2 : c.strong ? 2.5 : 1 } });
      if (names) text(slide, c.name || `R${c.row * 3 + c.col + 1}`,
        { x: x + cw - 0.4, y: y + 0.04, w: 0.36, h: 0.2, fontSize: 8, color: GRAY, align: "right" });
      (c.items || []).forEach(([letter, color], i) => {
        const d = 0.3, step = d + 0.07;
        marker(slide, letter, color, x + 0.12 + (i % 3) * step, y + (names ? 0.28 : 0.14) + Math.floor(i / 3) * step, d);
      });
      if (c.label) text(slide, c.label, { x: x + 0.08, y: y + ch - 0.32, w: cw - 0.16, h: 0.28, fontSize: 9,
        color: c.bad ? RED : BLACK, bold: !!(c.bad || c.strong) });
    }
  };

  // Plain table: header row bold, thin grey borders. rows: [[cells...], ...], first row is the header.
  const table = (slide, rows, x, y, w, colW, o) =>
    slide.addTable(
      rows.map((r, i) => r.map(cell => (i === 0 ? { text: String(cell), options: { bold: true } } : String(cell)))),
      Object.assign({ x, y, w, colW, rowH: 0.27, fontFace: FONT, fontSize: 11, color: BLACK, align: "left",
                      valign: "middle", border: { type: "solid", pt: 0.75, color: "999999" }, margin: 0.04 }, o));

  const caption = (slide, str, x, y, w) => text(slide, str, { x, y, w, h: 0.4, fontSize: 10, color: GRAY });

  const titleSlide = (titleText, subtitle, footer) => {
    const s = pres.addSlide();
    text(s, titleText, { x: 0.5, y: 1.8, w: 9.0, h: 0.8, fontSize: 36, bold: true });
    if (subtitle) text(s, subtitle, { x: 0.5, y: 2.65, w: 9.0, h: 0.5, fontSize: 18 });
    if (footer) text(s, footer, { x: 0.5, y: 4.6, w: 9.0, h: 0.4, fontSize: 12, color: GRAY });
    return s;
  };

  const thankYou = () => {
    const s = pres.addSlide();
    text(s, "Thank you", { x: 0.5, y: 2.3, w: 9.0, h: 0.9, fontSize: 36, bold: true, align: "center", valign: "middle" });
    return s;
  };

  return { FONT, BLACK, GRAY, LINE, RED, text, title, bullets, box, line, arrow, returnPath, marker, cellGrid,
           table, caption, titleSlide, thankYou };
}

module.exports = { make };
