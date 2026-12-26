# Exercise pictures

How the drawn loops in `app/src/pics/` were made. Kept so a grip, angle or exercise can be changed later.

- **Shapes:** the body is MakeHuman (CC0). Bones, muscles and tendons are BodyParts3D, © The Database Center for Life Science, licensed under CC Attribution 4.0 International. The app must keep that credit (it's at the bottom of Settings).
- **Tools:** Python with `bpy` (Blender), numpy, scipy, OpenCV, Pillow with AVIF. Paths assume a folder at `/home/claude/foot`.
- **Not in git (big):** the MakeHuman data folder (github.com/makehumancommunity/mpfb2), the BodyParts3D STL files, RepSet's sneaker mesh, fitted shapes (`*.pk`) and the drawn frames. The scripts rebuild all but the first three.

## Order

1. `legfit.py`, `footmap.py`, `anat.py`: fit the real leg under the model's skin.
2. `grips.py`, `holds.py`: hand poses for the foot mobilizations. `wear.py`: sneakers and joggers.
3. `anim2.py` (hands, skin on), `inside.py` (hands, skin off), `scene2.py` + `moves2.py` (whole-leg moves): draw the frames.
4. `pack3.py <move|all>`: shrink to AVIF sheets. `toapp.py`: copy into `app/src/pics/`.
5. Check: `chk/form.py` (joint angles), `chk/stack.py` (hands against the tendon and bones), `chk/recon.py` (shrunk against drawn), `chk/leak.py` (edges between cells).

## Sheets

Each move has up to five: `s` the whole picture with skin, `m` and `b` the part that changes under the skin (muscles, bones), `r` that part's soft outline, `f` the floor shadow, which never fades. `pics.json` holds the layout: `[x, y, width, height, columns, cell width, cell height, room around each cell]`. Keep a sheet under 8.8 megapixels; some phones can't open more.
