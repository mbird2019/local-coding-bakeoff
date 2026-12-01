"""Run model-written code against the hidden tests.
SUITE_SANDBOX=docker  : docker run --network none (used on the run host; image in SUITE_IMAGE)
SUITE_SANDBOX=local   : plain subprocess with a timeout (self-tests of hand-written code only)"""
import os, re, shutil, subprocess, tempfile

def run_unittests(solution_src, tests_path, timeout=90):
    d = tempfile.mkdtemp(prefix="suite-")
    try:
        os.chmod(d, 0o777)
        open(os.path.join(d, "solution.py"), "w").write(solution_src)
        shutil.copy(tests_path, os.path.join(d, "test_hidden.py"))
        mode = os.environ.get("SUITE_SANDBOX", "local")
        if mode == "docker":
            cmd = os.environ.get("SUITE_DOCKER", "docker").split() + ["run", "--rm", "--network", "none", "-m", "1g", "--cpus", "2", "--pids-limit", "256",
                   "-v", f"{d}:/w:rw", "-w", "/w", "-e", "PYTHONDONTWRITEBYTECODE=1",
                   os.environ.get("SUITE_IMAGE", "python:3.13-slim"),
                   "timeout", str(timeout - 5), "python", "-m", "unittest", "test_hidden"]
        else:
            cmd = ["timeout", str(timeout - 5), "python3", "-m", "unittest", "test_hidden"]
        try:
            p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False, "tests timed out"
        out = (p.stderr or "") + (p.stdout or "")
        if mode == "docker" and p.returncode in (125, 126, 127):
            return None, "infra: " + out.strip()[-120:]
        m = re.search(r"Ran (\d+) tests?", out)
        ran = int(m.group(1)) if m else 0
        if p.returncode == 0 and ran and re.search(r"^OK", out, re.M):
            return True, f"all {ran} hidden tests passed"
        if p.returncode == 124 or "Terminated" in out:
            return False, "tests timed out"
        f = re.search(r"FAILED \((.*?)\)", out)
        err = ""
        if not f:
            tail = [l for l in out.strip().splitlines() if l.strip()][-1:] or ["no output"]
            err = " " + tail[0][:100]
        return False, f"hidden tests failed ({f.group(1) if f else 'error'}) of {ran}{err}"
    finally:
        shutil.rmtree(d, ignore_errors=True)
