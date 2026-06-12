import os
from pathlib import Path

from invoke.tasks import task

ROOT = Path(__file__).parent.absolute()
CHIMERAX = "/Users/johnss51/Applications/ChimeraX-1.11.1.app/Contents/MacOS/ChimeraX"

# openeye-toolkits is not on public PyPI; it is served from OpenEye's index.
# Exposing it via PIP_EXTRA_INDEX_URL lets `devel install` resolve the bundle's
# dependencies (oeselect from PyPI, openeye-toolkits from here) automatically.
OPENEYE_INDEX = "https://pypi.anaconda.org/OpenEye/simple"


def _cx(c, cx_command, extra_env=None):
    """Run a ChimeraX command headlessly with a writable HOME for the cache lock."""
    env = os.environ.copy()
    env.setdefault("HOME", "/tmp/_oeselect_cxhome")
    if extra_env:
        env.update(extra_env)
    Path(env["HOME"]).mkdir(parents=True, exist_ok=True)
    c.run(f'{CHIMERAX} --nogui --silent --cmd "{cx_command} ; exit"', env=env, pty=False)


@task
def test(c):
    """Run the pytest unit suite using the project virtual environment."""
    c.run(f"cd {ROOT} && {ROOT}/.venv/bin/python -m pytest tests -v")


@task
def install(c):
    """Build and install the bundle into ChimeraX (also installs dependencies).

    Exposes the OpenEye package index so pip can resolve ``openeye-toolkits``
    (and ``oeselect``) during the install.
    """
    # ChimeraX's bundle builder builds from the current working directory, not
    # the path passed to ``devel install`` (which it uses only to read
    # pyproject.toml). ``cd`` first so the build always runs against this repo.
    _cx(c, f"cd {ROOT} ; devel install .", extra_env={"PIP_EXTRA_INDEX_URL": OPENEYE_INDEX})


@task
def build(c):
    """Build the bundle wheel via ChimeraX's bundle builder."""
    _cx(c, f"cd {ROOT} ; devel build .")


@task
def clean(c):
    """Remove ChimeraX bundle build artifacts."""
    _cx(c, f"cd {ROOT} ; devel clean .")
