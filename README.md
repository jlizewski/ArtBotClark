# ArtBotClark
Art bots for Clark

## Dev Setup

```cmdline
py -m venv .venv
.venv/Scripts/activate   # Windows: .venv\Scripts\activate

pip install uv
py -m uv pip install -e ".[dev]"
```

## Install

```cmdline
pyinstaller ArtBotClark.spec
```

## Poster Splitter

A standalone PyQt5 tool that splits a large image into a grid of standard
8.5" x 11" printer pages, so the printed pages can be taped/assembled edge
to edge to reproduce the original image at exact scale.

Run it with:

```cmdline
python -m artbotclark.poster_splitter_app
```

Workflow:

1. **Import Image** to load the artwork.
2. Set the paper grid's **Cols/Rows**, **Page Orientation**, and **Export
   DPI** (this controls the exact pixel size of each exported page: at
   300 DPI a portrait page is exactly 2550 x 3300 px).
3. Drag the image to move it, drag a corner handle to resize it, and drag
   the handle above it to rotate it — or use the numeric **Center X/Y**,
   **Width/Height**, and **Rotation** fields for exact placement. The red
   dashed lines show exactly where each page will be cut.
4. Use **Center in Grid** / **Fit to Grid** for quick alignment.
5. Click **Slice & Export**, choose an output folder, and each grid cell
   that overlaps the image is saved as a pixel-exact PNG (named
   `<image>_rowNN_colNN.png`) sized precisely to the page dimensions at the
   chosen DPI, along with an `_assembly_guide.png` reference image labeled
   with each page's row/column for reassembly.

Print each exported page at "Actual Size" / 100% scale (no "fit to page")
at the same DPI it was exported at, with no margins, so the pages line up
edge to edge.
