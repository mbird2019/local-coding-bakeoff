<NEED.md>
# NEED.md: photo renamer
A command-line tool for my laptop. I point it at a folder of JPEG photos from different cameras and it renames each file to `YYYY-MM-DD_HHMMSS_<original name>` using the date the photo was taken (EXIF DateTimeOriginal).
- By default it only shows what it would do (a dry run). With `--apply` it really renames.
- If two files would get the same new name, the second gets `-2`, the third `-3`, and so on, before the extension.
- A photo with no EXIF date uses the file's modified time, and the tool prints a warning line for it.
- Files that already have a name in the new format are left alone.
- Every `--apply` run writes `rename-log.tsv` in the folder (old name, new name), and `--undo` reads that file and puts the old names back. Undo refuses if a file it needs is missing.
- Only the given folder, not subfolders. Non-JPEG files are ignored.
Check list for the real machine: 1. Copy a folder of 20 real photos, run the tool without options and read the output. 2. Run with `--apply`, open two files in an image viewer. 3. Run `--undo` and confirm the original names are back.
</NEED.md>

<STACK.md>
# STACK.md
Python 3.11. Libraries: `Pillow` (read EXIF), `pytest` (tests), `ruff` (lint). Command line with the standard library `argparse`. Test all: `pytest -q`. Lint: `ruff check .`. Run: `python -m photorename FOLDER [--apply|--undo]`.
</STACK.md>

Above are NEED.md (what I want) and STACK.md (the tools chosen). Write the build order as PLAN.md for small local AI coding agents. Each agent sees only PLAN.md, NEED.md, STACK.md and the files already in the project, and does ONE step per session. It is not very smart: keep each step small and exact.

Rules for the plan:
- Start with a header block:
  Install: <what the dependency file must contain; the install itself is done by me>
  Test all: <one command>
  Lint: <one command>
- Then numbered steps, each in this exact shape:
  ### Step N: <short title>
  Files: <the one or two files this step creates or changes, plus its test file>
  Do: <plain description of what to build, the names of the functions/classes/commands it must have, and how they behave, including errors>
  Done when: `<one command that runs on the build box and passes only when the step is right>`
- Step 1 makes the project skeleton: the dependency file, the package folder, a version number, and one test that passes.
- Every step that adds behaviour also adds tests for it in the same step, and its Done when runs those tests.
- Everything that touches the camera, the screen, the sound, the network, other processes or the clock is in its own small piece with a stand-in that tests use. The build box has no hardware and no internet.
- Order the steps so each one only needs steps before it. Steps that only work on the real machine come last, are small, and have a Done when that still runs on the build box (for example: the module imports, and the command prints its help).
- The last step is "Check on the real machine": copy the check list from NEED.md word for word.
- Aim for 10 to 20 steps. No step should need more than about 150 new lines of code.

Reply with PLAN.md only.
