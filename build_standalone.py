#!/usr/bin/env python3
"""Packages the Three.js CAD viewer + GLB + STL parts into one standalone HTML file."""

from __future__ import annotations

import base64
import json
import re
import subprocess
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    viewer_dir = root / "viewer"
    models_dir = root / "models"
    parts_dir = models_dir / "parts"

    bundle_tmp = viewer_dir / ".bundle.tmp.js"
    esbuild_bin = root / "node_modules" / ".bin" / ("esbuild.cmd" if Path("C:/Windows").exists() else "esbuild")

    cmd = [
        str(esbuild_bin),
        str(viewer_dir / "app.js"),
        "--bundle",
        "--format=iife",
        "--minify",
        "--alias:three/addons=./viewer/vendor/jsm",
        f"--outfile={bundle_tmp}",
    ]
    subprocess.run(cmd, cwd=root, check=True)

    bundle_js = bundle_tmp.read_text(encoding="utf-8")
    bundle_tmp.unlink(missing_ok=True)

    # Escape any literal </script inside minified JS
    bundle_js = bundle_js.replace("</script", "<\\/script")

    html_src = (viewer_dir / "index.html").read_text(encoding="utf-8")
    css_src = (viewer_dir / "style.css").read_text(encoding="utf-8")

    glb_b64 = base64.b64encode((models_dir / "ldc1612_sensor_assembly.glb").read_bytes()).decode("ascii")
    pcb_glb_b64 = base64.b64encode((models_dir / "ballbar_alt_pcb.glb").read_bytes()).decode("ascii")
    stl_names = [
        "coil_bobbin.stl",
        "front_bushing.stl",
        "rear_bushing_slotted.stl",
        "delrin_stop_collar.stl",
        "front_end_cap.stl",
        "rf_radome_sleeve.stl",
        "battery_tray.stl",
        "rear_end_cap.stl",
    ]
    stls_b64 = {
        name: base64.b64encode((parts_dir / name).read_bytes()).decode("ascii")
        for name in stl_names
    }

    # Replace external CSS link with inline <style>
    html_out = re.sub(
        r'<link\s+rel="stylesheet"\s+href="\./style\.css"\s*/?>',
        lambda _: f"<style>\n{css_src}\n  </style>",
        html_src,
        count=1,
    )

    # Remove <script type="importmap">...</script>
    html_out = re.sub(
        r'<script\s+type="importmap">[\s\S]*?</script>\s*',
        "",
        html_out,
        count=1,
    )

    # Replace <script type="module" src="./app.js"></script> with embedded data + IIFE bundle
    payload_script = (
        "<script>\n"
        f"window.__EMBEDDED_GLB_B64__ = {json.dumps(glb_b64)};\n"
        f"window.__EMBEDDED_PCB_GLB_B64__ = {json.dumps(pcb_glb_b64)};\n"
        f"window.__EMBEDDED_STLS_B64__ = {json.dumps(stls_b64)};\n"
        "</script>\n"
        f"<script>\n{bundle_js}\n</script>"
    )
    html_out = re.sub(
        r'<script\s+type="module"\s+src="\./app\.js"\s*></script>',
        lambda _: payload_script,
        html_out,
        count=1,
    )

    out_path = root / "ldc1612_sensor_viewer.html"
    out_path.write_text(html_out, encoding="utf-8")

    # Self-contained verification checks
    assert '<link rel="stylesheet"' not in html_out, "External stylesheet link still present!"
    assert 'type="module"' not in html_out, "ES module script tag still present!"
    assert '<script type="importmap">' not in html_out, "Importmap still present!"
    assert 'src="./app.js"' not in html_out, "External app.js reference still present!"

    print(f"Built standalone HTML: {out_path} ({out_path.stat().st_size:,} bytes / {out_path.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
