---
name: simple-slides
description: Build plain, short slide decks (title, a few content slides, "Thank you") with figures drawn from ordinary editable shapes, rendered and checked before delivery. Use this whenever the user asks for slides, a deck, or a presentation and wants it simple, quick, plain, not fancy, or for an internal technical audience (problem statement, proposed approach, status update, design review), even if they do not say "simple"; also when they ask to turn a plan or document into a few slides, or to add one explanatory slide to such a deck. Prefer this over the generic pptx skill's "design ideas" unless the user explicitly wants a polished or branded deck.
---

# Simple slides

For decks that should say what they need to say and nothing more: white
background, one font, black text, short bullets, and figures made of plain
rectangles, circles, lines and tables so they can be edited afterwards in
PowerPoint or Google Slides. No icons, colour cards, dark title slides or stat
tiles.
Read this file, then build with `scripts/helpers.js`; consult the generic
pptx skill only for file-format gotchas, not for its design advice.

## 1. Decide the content first

- Target 4 to 6 slides: title, 2 to 4 content slides, "Thank you". A problem
  statement plus a proposed solution fits in three content slides.
- One idea per bullet, one sentence per bullet, 3 to 5 bullets per slide.
  If a slide needs a paragraph, it needs a figure instead.
- Prefer a figure that shows the mechanism over text that describes it: a
  grid of regions with items in them, a loop of boxes with arrows, a
  before/after pair of the same figure, a small table for an example.
- Label figure elements with short letters or names (A, B, R1, R2) and refer
  to them in the bullets, so figure and text explain each other.
- Write the deck for its audience, not for the person who asked. A technical
  team wants the mechanism and the decision; management wants the problem,
  the proposal and the cost.

## 2. Style rules

| Element | Rule |
|---|---|
| Background | white on every slide, including title and closing |
| Font | Arial everywhere (renders identically in LibreOffice QA and Office) |
| Colours | black text, black 1pt outlines, grey `666666` for captions; colour only to distinguish items in a figure (e.g. one colour per kind), red `C00000` only for the thing that is wrong |
| Title slide | title 36pt bold, one subtitle line 18pt, optional footer line 12pt grey; nothing else |
| Content slide | title 28pt bold at the top left, body 14 to 16pt, bullets with real bullet formatting |
| Figures | plain shapes: `rect` with white fill and 1pt outline, `ellipse` for markers (letter inside, white bold 9pt), `line` with `endArrowType: "triangle"` for arrows, dashed lines for return paths, `addTable` for examples |
| Emphasis | a thicker outline (2 to 2.5pt) or red outline on the one element that matters; no fills, shadows, gradients, icons or images |
| Closing | a single centred "Thank you" in 36pt bold |

Do not add: icon libraries, colour palettes, cards with tinted backgrounds,
dark slides, accent bars, speaker-note essays, roadmaps nobody asked for.

## 3. Build

1. Work in a scratch directory. `pptxgenjs` is not installed globally:
   `npm init -y >/dev/null && npm install pptxgenjs` there once per machine
   session, then run scripts with `NODE_PATH=$PWD/node_modules`.
2. Copy `scripts/example_deck.js` next to your work and edit it; it shows a
   title slide, a bulleted slide with a shape figure, a loop diagram, a
   before/after pair and the closing slide, all through `scripts/helpers.js`.
3. Geometry: the canvas is 10 x 5.625 in. Keep 0.5 in margins, titles at
   y 0.3, body from y 1.1 to 5.1. For two figures side by side use x 0.5 to
   4.45 and 5.55 to 9.5 with an arrow between.
4. pptxgenjs gotchas that bit before: `margin` is in points, not inches
   (`margin: 8`, never `0.12`); colours without `#`; every `addText` gets
   `isTextBox: true`; `bullet: true` per item and `breakLine: true` on all but
   the last; never share one options object between two calls.

## 4. Check before delivering

1. `python scripts/office/validate.py deck.pptx` from the generic pptx skill
   (needs a venv with `defusedxml lxml Pillow markitdown[pptx]`; see
   `references/environment.md`).
2. Render with `scripts/render.sh deck.pptx` (when the system
   LibreOffice has no Impress it downloads and runs a LibreOffice AppImage; ask the user
   first) and look at every
   slide image. Typical defects: a title wrapping into the figure captions,
   small labels colliding with the third marker in a row, text flush against
   a box edge (that is the `margin` unit mistake).
3. Fix in the script, rebuild, re-render only what changed.

## 5. Deliver

- Save the `.pptx` where the user can find it (their home directory unless
  told otherwise) and the rendered `.pdf` in the workspace so it opens in
  the IDE. Say both paths.
- Google Slides cannot be written without a connector. A publicly shared
  deck can be read through its export URLs; to put slides into it, give the
  user the `.pptx` and the steps: File, Import slides, upload, select all,
  delete the original blank slide. Imported shapes stay editable.
- Expect follow-ups of the form "add a slide showing X" or "remove the
  roadmap and say thank you"; keep the generator script so edits are a
  rebuild, not a redraw.
