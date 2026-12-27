import os
import shutil
import sys
from glob import glob
from pathlib import Path

from invoke.tasks import task

ROOT = Path(__file__).parent.absolute()

# openeye-toolkits is not on public PyPI; it is served from OpenEye's index.
# Exposing it via PIP_EXTRA_INDEX_URL lets `devel install` resolve the bundle's
# dependencies (vallis-chem from PyPI, openeye-toolkits from here) automatically.
OPENEYE_INDEX = "https://pypi.anaconda.org/OpenEye/simple"

# Glob patterns for the ChimeraX executable on each supported platform. These
# back the auto-detection fallback when no path is given explicitly, via the
# environment, or on PATH. Patterns may contain wildcards (e.g. version dirs).
_CHIMERAX_GLOBS = {
    "darwin": [
        "/Applications/ChimeraX*.app/Contents/MacOS/ChimeraX",
        str(Path.home() / "Applications/ChimeraX*.app/Contents/MacOS/ChimeraX"),
    ],
    "linux": [
        "/usr/bin/chimerax",
        "/usr/local/bin/chimerax",
        "/opt/UCSF/ChimeraX*/bin/ChimeraX",
    ],
    "win32": [
        r"C:\Program Files\ChimeraX*\bin\ChimeraX.exe",
        r"C:\Program Files\ChimeraX*\bin\ChimeraX-console.exe",
    ],
}


def _find_chimerax(explicit=None):
    """Locate the ChimeraX executable.

    Resolution order: an explicit path, the ``CHIMERAX`` environment variable,
    ``chimerax``/``ChimeraX`` on ``PATH``, then common per-platform install
    locations. Glob matches are reverse-sorted so a newer-looking install (by
    name) is preferred over an older one.

    :param explicit: Path supplied on the command line, if any.
    :returns: Path to an existing ChimeraX executable.
    :raises RuntimeError: When no ChimeraX executable can be found.
    """
    candidates = []
    if explicit:
        candidates.append(explicit)
    env_path = os.environ.get("CHIMERAX")
    if env_path:
        candidates.append(env_path)
    for name in ("chimerax", "ChimeraX"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for pattern in _CHIMERAX_GLOBS.get(sys.platform, []):
        candidates.extend(sorted(glob(pattern), reverse=True))

    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate

    raise RuntimeError(
        "Could not locate the ChimeraX executable. Pass --chimerax=<path>, set "
        "the CHIMERAX environment variable, put it on PATH, or install ChimeraX "
        "in a standard location."
    )


def _cx(c, chimerax, cx_command, extra_env=None):
    """Run a ChimeraX command headlessly with a writable HOME for the cache lock."""
    env = os.environ.copy()
    env.setdefault("HOME", "/tmp/_oeselect_cxhome")
    if extra_env:
        env.update(extra_env)
    Path(env["HOME"]).mkdir(parents=True, exist_ok=True)
    # Quote the executable so paths containing spaces (e.g. Windows "Program
    # Files") survive the shell invocation.
    c.run(f'"{chimerax}" --nogui --silent --cmd "{cx_command} ; exit"', env=env, pty=False)


@task
def test(c):
    """Run the pytest unit suite using the project virtual environment."""
    c.run(f"cd {ROOT} && {ROOT}/.venv/bin/python -m pytest tests -v")


@task(help={"chimerax": "Path to the ChimeraX executable (auto-detected if omitted)."})
def install(c, chimerax=None):
    """Build and install the bundle into ChimeraX (also installs dependencies).

    Exposes the OpenEye package index so pip can resolve ``openeye-toolkits``
    (and ``vallis-chem``) during the install.
    """
    cx = _find_chimerax(chimerax)
    # ChimeraX's bundle builder builds from the current working directory, not
    # the path passed to ``devel install`` (which it uses only to read
    # pyproject.toml). ``cd`` first so the build always runs against this repo.
    _cx(c, cx, f"cd {ROOT} ; devel install .", extra_env={"PIP_EXTRA_INDEX_URL": OPENEYE_INDEX})


@task(help={"chimerax": "Path to the ChimeraX executable (auto-detected if omitted)."})
def build(c, chimerax=None):
    """Build the bundle wheel via ChimeraX's bundle builder."""
    cx = _find_chimerax(chimerax)
    _cx(c, cx, f"cd {ROOT} ; devel build .")


@task(help={"chimerax": "Path to the ChimeraX executable (auto-detected if omitted)."})
def clean(c, chimerax=None):
    """Remove ChimeraX bundle build artifacts."""
    cx = _find_chimerax(chimerax)
    _cx(c, cx, f"cd {ROOT} ; devel clean .")
