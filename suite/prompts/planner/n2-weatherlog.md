<NEED.md>
# NEED.md: weather logger
A small Raspberry Pi program. Every 60 seconds it reads the temperature and humidity from a sensor on the Pi and appends one line to a CSV file (`timestamp,temp_c,humidity`). A tiny web page on port 8080 shows the latest reading and a line chart of the last 24 hours, and refreshes itself every 60 seconds.
- If the sensor read fails, log a line with empty values and the word `error` in an extra column, and keep running; after 5 failures in a row print a loud message to the console.
- The CSV rotates at midnight (local time) to a new file named `weather-YYYY-MM-DD.csv`.
- The page also offers a download link for today's CSV.
- It starts on boot as a service and survives a Wi-Fi outage (no network is needed to log).
Check list for the real machine: 1. Start it, wait 3 minutes, check the CSV has 3 lines. 2. Open the page from my phone. 3. Unplug the sensor for 2 minutes and look at the console and the CSV. 4. Reboot the Pi and confirm it logs again.
</NEED.md>

<STACK.md>
# STACK.md
Python 3.11. Libraries: `Flask` (web page), `adafruit-circuitpython-dht` (sensor, real machine only), `pytest`, `ruff`. The chart is drawn in the browser with a small inline SVG made by the server (no JavaScript libraries). Test all: `pytest -q`. Lint: `ruff check .`. Run: `python -m weatherlog`.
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
