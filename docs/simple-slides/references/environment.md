# Environment notes

- `pptxgenjs`: `npm install pptxgenjs` in a scratch directory. On Node 18 the current `sharp`
  may not load, so avoid rasterising icons (plain decks don't need it).
- A minimal LibreOffice (`core`/`common` without Impress) fails every
  `soffice --convert-to pdf` with "source file could not be loaded". `scripts/render.sh` then
  downloads a LibreOffice AppImage once and extracts it (no FUSE needed).
- For the validation tools make a virtual environment once:
  `python3 -m venv .qa && .qa/bin/pip install "markitdown[pptx]" python-pptx defusedxml lxml Pillow`.
- A Google Slides deck that anyone with the link can view can be read with
  `curl -L https://docs.google.com/presentation/d/<id>/export/pptx` (or `/export/pdf`).
- `pdftoppm` (poppler) writes one JPG per slide; look at every image.
