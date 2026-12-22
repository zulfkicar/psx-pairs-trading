"""Run study.ipynb in a new kernel, with no reuse of saved results."""
import argparse
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat
from nbclient import NotebookClient


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, help="Historical PSX quotes (CSV or Parquet, see METHODS.md)")
    parser.add_argument("--save", action="store_true", help="Replace saved historical outputs (requires --panel)")
    args = parser.parse_args()
    if args.save and not args.panel:
        parser.error("Refusing to replace historical results with a simulation")
    if args.save:
        from inputs import historical, verify_study
        verify_study(historical(args.panel))
    here = Path(__file__).resolve().parent
    env = os.environ.copy()
    env["PAIRS_PANEL"] = str(args.panel.resolve(strict=True)) if args.panel else ""
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env[key] = "1"
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    nb = nbformat.read(here / "study.ipynb", as_version=4)
    cells = [c for c in nb.cells if c.cell_type == "code"]
    for c in cells:
        c.outputs = []
        c.execution_count = None
    with TemporaryDirectory(dir=here, prefix=".kernel-") as temp:
        for key in ("IPYTHONDIR", "MPLCONFIGDIR", "JUPYTER_CONFIG_DIR", "JUPYTER_RUNTIME_DIR",
                    "TEMP", "TMP", "TMPDIR"):
            os.environ[key] = env[key] = temp
        client = NotebookClient(nb, timeout=120, kernel_name="python3", record_timing=False)
        client.execute(cwd=str(here), env=env)
    nbformat.validate(nb)
    assert [c.execution_count for c in cells] == list(range(1, len(cells)+1))
    outputs = [o for c in cells for o in c.outputs]
    assert not any(o.output_type == "error" or o.get("name") == "stderr" for o in outputs)
    images = sum("image/png" in o.get("data", {}) for o in outputs)
    assert images >= 12 and all(c.outputs for c in cells if "# check" in c.source)
    streams = "\n".join(o.text for o in outputs if o.output_type == "stream")
    assert "Prefix and future perturbation checks passed" in streams
    if args.panel:
        for expected in ("Equilibrium 4950", "Prediction 9900", "Within strict cash",
                         "Across strict cash", "-4.156", "0.416", "2024-04-25",
                         "24 months, 490 sessions", "36 months, 739 sessions",
                         "Shortlisted in both windows: 4"):
            assert expected in streams, expected
    else:
        assert "SYNTHETIC CONTROL" in streams
    print(f"{len(cells)} cells executed in order, {images} embedded PNG figures")
    for o in outputs:
        if o.output_type == "stream":
            print(o.text.rstrip())
    if args.save:
        nbformat.write(nb, here / "study.ipynb")


if __name__ == "__main__":
    if sys.platform == "win32" and sys.version_info < (3, 14):
        import asyncio
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    main()
