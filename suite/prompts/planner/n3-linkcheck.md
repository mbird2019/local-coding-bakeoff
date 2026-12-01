<NEED.md>
# NEED.md: link checker
A command-line tool that reads a Markdown file, finds every `http` or `https` link in it (both `[text](url)` links and bare URLs), checks each unique URL and prints a report.
- A link is OK on status 200 to 299, REDIRECT on 301, 302, 307 or 308 (report where it points), DEAD on 404 or 410, and ERROR on other statuses, timeouts and connection problems.
- It tries HEAD first and falls back to GET when the server answers 405 or 501.
- At most 8 checks run at once, each with a 10 second timeout, and at most 3 redirects are followed when `--follow` is given; without it the redirect is only reported.
- The report lists each URL once with the line numbers where it appears, grouped by result. The exit code is 0 when nothing is DEAD or ERROR, 1 otherwise, 2 for a bad command line.
- `--json` prints the report as JSON instead of text.
Check list for the real machine: 1. Run it on a README of mine with about 30 links. 2. Add one link to a page that does not exist and check that it is reported DEAD and the exit code is 1. 3. Run with `--json` and open the result in a JSON viewer.
</NEED.md>

<STACK.md>
# STACK.md
Python 3.11. Libraries: `httpx` (HTTP, async), `pytest`, `pytest-asyncio`, `ruff`. Command line with `argparse`. Tests start a throwaway local HTTP server in-process instead of using the internet. Test all: `pytest -q`. Lint: `ruff check .`. Run: `python -m linkcheck FILE.md [--follow] [--json]`.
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
