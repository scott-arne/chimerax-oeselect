import os
from pathlib import Path

from invoke.tasks import task

ROOT = Path(__file__).parent.absolute()
CHIMERAX = "/Users/johnss51/Applications/ChimeraX-1.11.1.app/Contents/MacOS/ChimeraX"


def _cx(c, cx_command):
    """Run a ChimeraX command headlessly with a writable HOME for the cache lock."""
    env = os.environ.copy()
    env.setdefault("HOME", "/tmp/_pysel_cxhome")
    Path(env["HOME"]).mkdir(parents=True, exist_ok=True)
    c.run(f'{CHIMERAX} --nogui --silent --cmd "{cx_command} ; exit"', env=env, pty=False)


@task
def test(c):
    """Run the pytest unit suite using the project virtual environment."""
    c.run(f"cd {ROOT} && {ROOT}/.venv/bin/python -m pytest tests -v")


@task
def install(c):
    """Build and install the bundle into ChimeraX (also installs dependencies)."""
    _cx(c, f"devel install {ROOT}")


@task
def build(c):
    """Build the bundle wheel via ChimeraX's bundle builder."""
    _cx(c, f"devel build {ROOT}")


@task
def clean(c):
    """Remove ChimeraX bundle build artifacts."""
    _cx(c, f"devel clean {ROOT}")
