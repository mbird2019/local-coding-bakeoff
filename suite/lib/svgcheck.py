import os, re, subprocess, tempfile, shutil
import xml.etree.ElementTree as ET
from lib.common import svg_block
from lib.png import color_stats

def render(svg, png_path):
    """rsvg-convert, in the docker image when SUITE_SANDBOX=docker."""
    d = tempfile.mkdtemp(prefix="svg-")
    try:
        os.chmod(d, 0o777)
        open(os.path.join(d, "in.svg"), "w").write(svg)
        if os.environ.get("SUITE_SANDBOX") == "docker":
            cmd = os.environ.get("SUITE_DOCKER", "docker").split() + ["run", "--rm", "--network", "none", "-m", "1g", "-v", f"{d}:/w:rw", "-w", "/w",
                   os.environ.get("SUITE_RENDER_IMAGE", "suite-render"), "timeout", "60",
                   "rsvg-convert", "-w", "800", "-o", "out.png", "in.svg"]
        else:
            cmd = ["rsvg-convert", "-w", "800", "-o", os.path.join(d, "out.png"), os.path.join(d, "in.svg")]
        p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=90)
        out = os.path.join(d, "out.png")
        if os.environ.get("SUITE_SANDBOX") == "docker" and p.returncode in (125, 126, 127):
            raise RuntimeError("infra: " + p.stderr.strip()[-120:])
        if p.returncode != 0 or not os.path.exists(out):
            return None, "rsvg-convert failed: " + (p.stderr.strip().splitlines() or ["?"])[-1][:100]
        data = open(out, "rb").read()
        if png_path:
            os.makedirs(os.path.dirname(png_path), exist_ok=True)
            open(png_path, "wb").write(data)
        return data, ""
    finally:
        shutil.rmtree(d, ignore_errors=True)

def check_svg(answer, ctx, min_text=0):
    svg = svg_block(answer)
    if svg is None:
        return False, "no <svg>...</svg> in the reply"
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return False, f"not well-formed XML ({str(e)[:60]})"
    if not root.tag.endswith("}svg") and root.tag != "svg":
        return False, "root element is not svg"
    if not root.get("viewBox"):
        return False, "no viewBox attribute"
    if min_text and len(re.findall(r"<text\b", svg)) < min_text:
        return False, f"fewer than {min_text} <text> labels"
    data, err = render(svg, (ctx or {}).get("png"))
    if data is None:
        return False, err
    try:
        ncol, top, opaque = color_stats(data)
    except Exception as e:
        return False, f"cannot read the render ({str(e)[:60]})"
    if ncol < 8 or top > 0.97 or opaque < 0.02:
        return False, f"renders blank-ish ({ncol} colours, {top:.0%} one colour)"
    return True, f"valid SVG, renders ({ncol} colour bins)"
