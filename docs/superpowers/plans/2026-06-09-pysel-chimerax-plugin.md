# pysel ChimeraX Plugin Implementation Plan

**Goal:** Repurpose this repo into a pure-Python ChimeraX bundle that registers a `pyselect` command (alias `pysel`) which evaluates a PyMOL-style selection string with the `oeselect` engine and sets the on-screen selection to the matching atoms.

**Architecture:** A ChimeraX bundle whose `src/` directory installs as the `chimerax.pysel` module. The command writes each target `AtomicStructure` to a temporary PDB (ChimeraX's own writer), reads it back into an OpenEye `OEGraphMol` with `oechem`, runs `oeselect.select(oemol, text)` to get matching OpenEye atom indices, then maps those indices positionally back to ChimeraX atoms (verified 1:1 by atom order) and sets them selected.

**Tech Stack:** Python 3.11 (ChimeraX bundled), ChimeraX BundleAPI / `chimerax.bundle_builder.cx_pep517` build backend, `oeselect`, `openeye-toolkits` (`oechem`), pytest, ruff, mypy.

---

## Key verified facts (do not re-derive)

These were confirmed empirically against the installed software before this plan was written:

- **`oeselect.select(mol, text)`** returns a **`list[int]`** of OpenEye atom indices (equal to `atom.GetIdx()`). Source: `oeselect` 1.3.8.
- **Parse errors** raise **`ValueError`** with message `"Failed to parse selection: <text>"`.
- **Selection syntax is PyMOL-style**: `elem C`, `chain A`, `backbone`, `protein`, `ligand around 5`. (`element C` is INVALID — it is `elem`.)
- **Atom-order mapping is 1:1 and reliable.** ChimeraX's PDB writer (`save file.pdb models #N`) emits atoms in `structure.atoms` order; `oechem.OEReadMolecule` preserves input atom order. Verified on a 2575-atom structure (2GBP): the *i*-th OpenEye atom matched the *i*-th `structure.atoms` atom on name, chain, residue number, residue name, and coordinates. The plan therefore maps OpenEye index *i* → `structure.atoms[i]` and asserts the identity key in tests.
- **ChimeraX selection:** set via `atoms.selected = True` on an `Atoms` collection. Clear current selection with `session.selection.clear()`. Idiomatic subsetting: `structure.atoms.filter(index_array)` where `index_array` is a NumPy int array.
- **ChimeraX bundle layout:** the build backend maps the `src/` directory itself to module `chimerax.pysel`; module files live directly in `src/` (e.g. `src/cmd.py` → `chimerax.pysel.cmd`).
- **ChimeraX executable** for headless runs: `~/Applications/ChimeraX-1.11.1.app/Contents/MacOS/ChimeraX`. Headless invocations from a restricted shell must set a writable `HOME` (e.g. `HOME=/tmp/_cxhome`) or ChimeraX fails acquiring its toolshed cache lock.
- **Reference Python for unit tests** (has `oeselect` + `openeye` + license): `/Users/johnss51/Applications/micromamba/envs/main/bin/python`. The task creates a project `.venv`; see Task 1.
- **OE license:** `OE_LICENSE=/Users/johnss51/Support/openeye/oe_license.txt` (already set in the environment).

## Network / proxy note

If any `pip`/`uv` step fails to reach an index, export the corporate proxy settings from your shell environment first.

`oeselect` and `openeye-toolkits` are already installed in the `main` env; tests use a `.venv` that references them (Task 1).

---

## File Structure

Files to **create**:

- `pyproject.toml` — bundle metadata, `cx_pep517` build backend, `[tool.chimerax]` command table, ruff/mypy/pytest config (replaces the existing SWIG-oriented `pyproject.toml`).
- `src/__init__.py` — `BundleAPI` subclass + `register_command`; holds `__version__`.
- `src/engine.py` — `selected_indices(oemol, text) -> list[int]`; thin `oeselect` wrapper.
- `src/convert.py` — `structure_to_oemol(structure) -> tuple[OEGraphMol, list]`; temp-PDB round-trip + ordered ChimeraX-atom list; `map_indices_to_atoms(...)`.
- `src/cmd.py` — `pyselect(session, selection, structures=None)` + `CmdDesc`; orchestration, selection mutation, logging, `UserError`s.
- `src/py.typed` — PEP 561 marker (empty file).
- `tests/__init__.py` — empty.
- `tests/conftest.py` — pytest markers + skip logic when `openeye`/`oeselect` unavailable; shared fixtures.
- `tests/test_version.py` — version smoke test.
- `tests/test_engine.py` — `engine.selected_indices` against real `oeselect`.
- `tests/test_convert.py` — atom-index↔atom mapping logic.
- `tasks.py` — invoke tasks adapted to ChimeraX dev workflow.
- `.pre-commit-config.yaml` — ruff + mypy hooks (python-scott style).
- `README.md` — rewritten for the ChimeraX bundle.

Files to **delete** (SWIG/C++/OpenEye-build scaffold):

- `include/`, `src/pysel.cpp`, `swig/`, `CMakeLists.txt`, `CMakePresets.json`, `vrzn.toml`, `scripts/build_python.py`, `python/`, `.github/workflows/build-wheels.yml`, `tests/cpp/`, `tests/CMakeLists.txt`, `tests/python/`, and the `build/` directory.

Files to **modify**:

- `.gitignore` — strip SWIG/CMake/Doxygen-specific entries; keep python-scott + ChimeraX-relevant ignores.
- `LICENSE` — keep (MIT).

---

## Task 1: Clean the scaffold and establish the bundle skeleton

**Files:**
- Delete: `include/`, `src/pysel.cpp`, `swig/`, `CMakeLists.txt`, `CMakePresets.json`, `vrzn.toml`, `scripts/build_python.py`, `python/`, `.github/workflows/build-wheels.yml`, `tests/cpp/`, `tests/CMakeLists.txt`, `tests/python/`, `build/`
- Create: `pyproject.toml` (overwrite), `src/__init__.py` (overwrite), `src/py.typed`, `tests/__init__.py`, `tests/test_version.py`
- Modify: `.gitignore`

- [ ] **Step 1: Inspect current git state**

Run: `cd /Users/johnss51/Development/chimera/pysel && git status --short`
Expected: the staged `A`/`AM` scaffold files listed in the repo's initial state.

- [ ] **Step 2: Remove the SWIG/C++/build scaffold**

```bash
cd /Users/johnss51/Development/chimera/pysel
git rm -r --cached --quiet include swig python scripts tests/cpp tests/python .github/workflows/build-wheels.yml CMakeLists.txt CMakePresets.json vrzn.toml tests/CMakeLists.txt src/pysel.cpp 2>/dev/null || true
rm -rf include swig python scripts tests/cpp tests/python build CMakeLists.txt CMakePresets.json vrzn.toml tests/CMakeLists.txt src/pysel.cpp
```

Note: `include/pysel/pysel.h` is removed with the `include` directory. `.github/workflows/` may now be empty; leave the empty `.github` dir or remove it — either is fine.

- [ ] **Step 3: Write the new `pyproject.toml`**

Create `pyproject.toml`:

```toml
# Packaging configuration for the ChimeraX-Pysel bundle.
# Built with ChimeraX's bundle builder PEP 517 backend, not plain setuptools.
[build-system]
requires = ["ChimeraX-BundleBuilder"]
build-backend = "chimerax.bundle_builder.cx_pep517"

[project]
name = "ChimeraX-Pysel"
license = "MIT"
authors = [{ name = "Scott Arne Johnson", email = "scott.johnson@bms.com" }]
description = "PyMOL-style atom selections for ChimeraX, powered by oeselect."
dependencies = ["oeselect", "openeye-toolkits"]
dynamic = ["version", "classifiers", "requires-python"]

[project.readme]
content-type = "text/markdown"
file = "README.md"

[tool.chimerax]
category = "Structure Analysis"
package = "chimerax.pysel"
min-session-version = 1
max-session-version = 1
custom-init = false

[tool.chimerax.command.pyselect]
category = "Structure Analysis"
description = "Select atoms using a PyMOL-style oeselect selection string."

[tool.chimerax.command.pysel]
category = "Structure Analysis"
description = "Alias of pyselect: select atoms using a PyMOL-style selection string."

# ---------------------------------------------------------------------------
# Tooling (python-scott conventions)
# ---------------------------------------------------------------------------
[tool.ruff]
line-length = 120
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "UP", "B", "SIM"]
ignore = ["E501", "B008"]

[tool.ruff.lint.isort]
known-first-party = ["chimerax.pysel"]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_ignores = true
ignore_missing_imports = true
exclude = ["tests/", "build/", "dist/"]

[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "openeye: tests that require openeye-toolkits and a valid license",
]
```

Note: `version`, `classifiers`, and `requires-python` are declared `dynamic` because ChimeraX's build backend supplies `classifiers`/`requires-python` itself and reads `__version__` from `src/__init__.py`.

- [ ] **Step 4: Write `src/__init__.py` (BundleAPI + version)**

Create `src/__init__.py`. `__version__` MUST be the first uncommented line (ChimeraX dynamic-version requirement):

```python
__version__ = "0.1.0"

from chimerax.core.toolshed import BundleAPI


class _PyselBundleAPI(BundleAPI):
    """ChimeraX bundle entry point for the pysel selection command."""

    api_version = 1

    @staticmethod
    def register_command(bi, ci, logger):
        """Register the pyselect/pysel command when first invoked.

        :param bi: BundleInfo for this bundle.
        :param ci: CommandInfo for the command being registered.
        :param logger: ChimeraX logger.
        """
        from chimerax.core.commands import register

        from . import cmd

        register(ci.name, cmd.pyselect_desc, cmd.pyselect, logger=logger)


bundle_api = _PyselBundleAPI()
```

Note: both `pyselect` and `pysel` are declared as commands in `pyproject.toml`; ChimeraX calls `register_command` for each, and `ci.name` is the specific command name being registered. Registering the same function/`CmdDesc` under whichever `ci.name` is requested gives two real commands with identical behavior (simpler and more robust than `create_alias`).

- [ ] **Step 5: Create marker and test scaffold files**

```bash
cd /Users/johnss51/Development/chimera/pysel
mkdir -p tests
: > src/py.typed
: > tests/__init__.py
```

Create `tests/test_version.py`:

```python
import re


def test_version_is_pep440():
    """The bundle exposes a PEP 440-style version string."""
    # Read __version__ without importing chimerax (unavailable outside ChimeraX).
    import pathlib

    init_text = (pathlib.Path(__file__).parent.parent / "src" / "__init__.py").read_text()
    match = re.search(r'^__version__ = "([^"]+)"', init_text, re.MULTILINE)
    assert match is not None, "src/__init__.py must define __version__ on its first line"
    assert re.match(r"^\d+\.\d+\.\d+", match.group(1))
```

Rationale: `src/__init__.py` imports `chimerax`, which does not exist outside ChimeraX, so the version test reads the file as text rather than importing it.

- [ ] **Step 6: Rewrite `.gitignore`**

Overwrite `.gitignore` with the python-scott baseline plus ChimeraX/OpenEye entries:

```gitignore
# Byte-compiled / optimized / DLL files
__pycache__/
*.py[cod]
*$py.class

# C extensions
*.so
*.dylib
*.a

# Distribution / packaging
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
parts/
sdist/
var/
wheels/
*.egg-info/
*.egg
MANIFEST

# Installer logs
pip-log.txt
pip-delete-this-directory.txt

# Virtual environments
.venv/
venv/
env/
ENV/
.python-version

# Unit test / coverage reports
.pytest_cache/
.coverage
.coverage.*
coverage.xml
htmlcov/
.tox/
.nox/
.cache

# Type checking / linting
.mypy_cache/
.dmypy.json
dmypy.json
.ruff_cache/

# Logs
*.log

# Editors and IDEs
.idea/
.vscode/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# OpenEye license
oe_license.txt

# Planning artifacts
.claude
.superpowers
docs/plans
docs/specs
docs/superpowers
```

- [ ] **Step 7: Create the test virtual environment**

Create a `.venv` that can import `oeselect`/`openeye` (reuse the `main` env's installs via `--system-site-packages` is unreliable across interpreter versions, so install pytest into a venv built on the reference interpreter):

```bash
cd /Users/johnss51/Development/chimera/pysel
uv venv --python /Users/johnss51/Applications/micromamba/envs/main/bin/python .venv
.venv/bin/python -m pip install --quiet pytest
.venv/bin/python -c "import oeselect, openeye.oechem; print('engine OK')"
```

Expected: `engine OK`. The `.venv` shares the `main` interpreter, so `oeselect`/`openeye` resolve via that interpreter's site-packages.

If `import oeselect` fails here, STOP and report — the engine must be importable for the test suite.

- [ ] **Step 8: Run the version test**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests/test_version.py -v`
Expected: PASS.

- [ ] **Step 9: Commit**

```bash
cd /Users/johnss51/Development/chimera/pysel
git add -A
git commit -m "Remove SWIG scaffold; scaffold ChimeraX-Pysel bundle"
```

---

## Task 2: Selection engine wrapper (`src/engine.py`)

**Files:**
- Create: `src/engine.py`
- Test: `tests/test_engine.py`, `tests/conftest.py`

- [ ] **Step 1: Write `tests/conftest.py` (skip logic + fixtures)**

Create `tests/conftest.py`:

```python
import pytest

oechem = pytest.importorskip("openeye.oechem", reason="openeye-toolkits not available")
pytest.importorskip("oeselect", reason="oeselect not available")


@pytest.fixture
def aspirin():
    """An OEGraphMol of aspirin with explicit hydrogens (no 3D coords needed)."""
    mol = oechem.OEGraphMol()
    oechem.OESmilesToMol(mol, "CC(=O)OC1=CC=CC=C1C(=O)O")
    oechem.OEAddExplicitHydrogens(mol)
    return mol


@pytest.fixture
def dipeptide_pdb_text():
    """A minimal 2-residue (ALA/GLY) PDB string with coordinates."""
    return (
        "ATOM      1  N   ALA A   1      11.104  13.207  10.000  1.00  0.00           N\n"
        "ATOM      2  CA  ALA A   1      12.560  13.207  10.000  1.00  0.00           C\n"
        "ATOM      3  C   ALA A   1      13.000  14.650  10.000  1.00  0.00           C\n"
        "ATOM      4  O   ALA A   1      12.200  15.560  10.000  1.00  0.00           O\n"
        "ATOM      5  CB  ALA A   1      13.100  12.400  11.200  1.00  0.00           C\n"
        "ATOM      6  N   GLY B   2      14.300  14.800  10.000  1.00  0.00           N\n"
        "ATOM      7  CA  GLY B   2      14.900  16.100  10.000  1.00  0.00           C\n"
        "ATOM      8  C   GLY B   2      16.400  16.000  10.000  1.00  0.00           C\n"
        "ATOM      9  O   GLY B   2      17.000  14.950  10.000  1.00  0.00           O\n"
        "TER\nEND\n"
    )


@pytest.fixture
def dipeptide_mol(dipeptide_pdb_text):
    """An OEGraphMol read from the dipeptide PDB string."""
    ifs = oechem.oemolistream()
    ifs.SetFormat(oechem.OEFormat_PDB)
    ifs.openstring(dipeptide_pdb_text)
    mol = oechem.OEGraphMol()
    oechem.OEReadMolecule(ifs, mol)
    ifs.close()
    return mol
```

- [ ] **Step 2: Write the failing test**

Create `tests/test_engine.py`:

```python
import pytest

pytestmark = pytest.mark.openeye


def test_selected_indices_returns_carbon_atom_indices(aspirin):
    """`elem C` returns exactly the carbon atom indices, as a list of ints."""
    from openeye import oechem

    from chimerax_pysel_src import engine  # see Step 2 note on import path

    result = engine.selected_indices(aspirin, "elem C")
    expected = sorted(a.GetIdx() for a in aspirin.GetAtoms() if a.GetAtomicNum() == 6)
    assert isinstance(result, list)
    assert all(isinstance(i, int) for i in result)
    assert sorted(result) == expected


def test_selected_indices_chain_selection(dipeptide_mol):
    """`chain A` selects the 5 ALA atoms in the dipeptide."""
    from chimerax_pysel_src import engine

    result = engine.selected_indices(dipeptide_mol, "chain A")
    assert sorted(result) == [0, 1, 2, 3, 4]


def test_invalid_selection_raises_valueerror(aspirin):
    """A malformed selection raises ValueError with the parser message."""
    from chimerax_pysel_src import engine

    with pytest.raises(ValueError, match="Failed to parse selection"):
        engine.selected_indices(aspirin, "this is not (( valid")


def test_empty_selection_raises_valueerror(aspirin):
    """Whitespace-only selection text raises ValueError before calling oeselect."""
    from chimerax_pysel_src import engine

    with pytest.raises(ValueError):
        engine.selected_indices(aspirin, "   ")
```

**Import-path note:** outside ChimeraX, `src/` is not importable as `chimerax.pysel`. To unit-test the pure-Python modules, add a `conftest.py` shim that maps the `src` directory onto an importable name. Append to `tests/conftest.py`:

```python
import importlib.util
import pathlib
import sys

_SRC = pathlib.Path(__file__).parent.parent / "src"


def _load(module_name, filename):
    spec = importlib.util.spec_from_file_location(
        f"chimerax_pysel_src.{module_name}", _SRC / filename
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Register a lightweight package so `from chimerax_pysel_src import engine` works.
if "chimerax_pysel_src" not in sys.modules:
    pkg = type(sys)("chimerax_pysel_src")
    pkg.__path__ = [str(_SRC)]
    sys.modules["chimerax_pysel_src"] = pkg
```

This loads `src/engine.py` and `src/convert.py` as `chimerax_pysel_src.engine` / `.convert` without requiring ChimeraX. (The modules under test must not import `chimerax` at module top level — only `engine` and `convert` are tested this way, and neither imports `chimerax`. `convert` imports `chimerax.pdb` lazily inside the function; see Task 3.)

- [ ] **Step 3: Run the test to verify it fails**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests/test_engine.py -v`
Expected: FAIL — `ModuleNotFoundError`/`AttributeError` for `engine.selected_indices`.

- [ ] **Step 4: Implement `src/engine.py`**

Create `src/engine.py`:

```python
"""Thin wrapper around the oeselect selection engine.

Isolating oeselect here keeps the dependency in one place and makes the
selection step easy to test and to mock.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from openeye import oechem


def selected_indices(oemol: "oechem.OEMolBase", selection: str) -> list[int]:
    """Return the OpenEye atom indices matching a PyMOL-style selection.

    :param oemol: The molecule to evaluate the selection against.
    :param selection: A PyMOL-style selection string (e.g. ``"protein and chain A"``).
    :returns: Atom indices (``atom.GetIdx()`` values) matching the selection.
    :raises ValueError: If ``selection`` is blank or cannot be parsed.
    """
    if not selection or not selection.strip():
        raise ValueError("Empty selection string.")

    import oeselect

    # oeselect.select raises ValueError("Failed to parse selection: ...") on bad input.
    return list(oeselect.select(oemol, selection))
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests/test_engine.py -v`
Expected: PASS (4 tests).

- [ ] **Step 6: Lint and type-check the new module**

Run: `cd /Users/johnss51/Development/chimera/pysel && ruff check src/engine.py && mypy src/engine.py`
Expected: no errors. (`ruff`/`mypy` are on PATH per user environment.)

- [ ] **Step 7: Commit**

```bash
cd /Users/johnss51/Development/chimera/pysel
git add src/engine.py tests/conftest.py tests/test_engine.py
git commit -m "Add oeselect engine wrapper with tests"
```

---

## Task 3: Structure→OEMol conversion and atom mapping (`src/convert.py`)

**Files:**
- Create: `src/convert.py`
- Test: `tests/test_convert.py`

This module has two responsibilities: (a) write a ChimeraX structure to a temp PDB and read it back as an `OEGraphMol`, capturing the ordered list of source ChimeraX atoms; (b) translate OpenEye atom indices back to ChimeraX atoms. Responsibility (b) is pure and fully testable; responsibility (a) needs ChimeraX and is exercised by the manual smoke test (Task 5).

- [ ] **Step 1: Write the failing test for index→atom mapping**

Create `tests/test_convert.py`:

```python
import pytest

pytestmark = pytest.mark.openeye


class FakeAtom:
    """Stand-in for a ChimeraX Atom with just the attributes convert reads."""

    def __init__(self, name, chain_id, number, res_name, coord):
        self.name = name
        self._chain_id = chain_id
        self._number = number
        self._res_name = res_name
        self.coord = coord
        self.residue = type(
            "FakeResidue", (), {"chain_id": chain_id, "number": number, "name": res_name}
        )()


def _dipeptide_fake_atoms():
    return [
        FakeAtom("N", "A", 1, "ALA", (11.104, 13.207, 10.000)),
        FakeAtom("CA", "A", 1, "ALA", (12.560, 13.207, 10.000)),
        FakeAtom("C", "A", 1, "ALA", (13.000, 14.650, 10.000)),
        FakeAtom("O", "A", 1, "ALA", (12.200, 15.560, 10.000)),
        FakeAtom("CB", "A", 1, "ALA", (13.100, 12.400, 11.200)),
        FakeAtom("N", "B", 2, "GLY", (14.300, 14.800, 10.000)),
        FakeAtom("CA", "B", 2, "GLY", (14.900, 16.100, 10.000)),
        FakeAtom("C", "B", 2, "GLY", (16.400, 16.000, 10.000)),
        FakeAtom("O", "B", 2, "GLY", (17.000, 14.950, 10.000)),
    ]


def test_map_indices_to_atoms_selects_correct_atoms():
    """Index list maps positionally to the ordered ChimeraX atom list."""
    from chimerax_pysel_src import convert

    atoms = _dipeptide_fake_atoms()
    selected = convert.map_indices_to_atoms([0, 1, 2, 3, 4], atoms)
    assert [a.name for a in selected] == ["N", "CA", "C", "O", "CB"]
    assert {a.residue.chain_id for a in selected} == {"A"}


def test_map_indices_to_atoms_ignores_out_of_range():
    """Indices beyond the atom list are skipped (count-mismatch safety)."""
    from chimerax_pysel_src import convert

    atoms = _dipeptide_fake_atoms()
    selected = convert.map_indices_to_atoms([7, 8, 99], atoms)
    assert [a.name for a in selected] == ["C", "O"]


def test_identity_key_matches_oemol_after_roundtrip(dipeptide_mol):
    """The OEMol read from PDB exposes residue keys matching the source atoms.

    This protects the positional-mapping assumption: OpenEye atom i must carry
    the same identity (name/chain/resnum/resname) as ChimeraX atom i.
    """
    from openeye import oechem

    from chimerax_pysel_src import convert

    atoms = _dipeptide_fake_atoms()
    assert dipeptide_mol.NumAtoms() == len(atoms)
    for oeatom in dipeptide_mol.GetAtoms():
        idx = oeatom.GetIdx()
        res = oechem.OEAtomGetResidue(oeatom)
        cx = atoms[idx]
        assert oeatom.GetName().strip() == cx.name
        assert res.GetChainID() == cx.residue.chain_id
        assert res.GetResidueNumber() == cx.residue.number
        assert res.GetName().strip() == cx.residue.name


def test_oemol_identity_key_function(dipeptide_mol):
    """convert.oeatom_identity_key returns a stable (name, chain, resi, icode, resn) tuple."""
    from chimerax_pysel_src import convert

    first = next(iter(dipeptide_mol.GetAtoms()))
    key = convert.oeatom_identity_key(first)
    assert key == ("N", "A", 1, " ", "ALA")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests/test_convert.py -v`
Expected: FAIL — `chimerax_pysel_src.convert` has no `map_indices_to_atoms` / `oeatom_identity_key`.

- [ ] **Step 3: Implement `src/convert.py`**

Create `src/convert.py`:

```python
"""Convert a ChimeraX AtomicStructure to an OpenEye molecule and map atoms back.

The conversion writes the structure to a temporary PDB using ChimeraX's own
writer and reads it back with oechem. Both writers preserve atom order, so the
i-th OpenEye atom corresponds to the i-th atom in ``structure.atoms``; that
positional correspondence is the mapping. Identity keys (atom name, chain,
residue number, insertion code, residue name) are available on both sides and
are asserted in tests to guard the assumption.
"""

from __future__ import annotations

import os
import tempfile
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from openeye import oechem


def oeatom_identity_key(oeatom: "oechem.OEAtomBase") -> tuple[str, str, int, str, str]:
    """Return a stable identity key for an OpenEye atom.

    :param oeatom: The OpenEye atom.
    :returns: ``(atom_name, chain_id, residue_number, insertion_code, residue_name)``.
    """
    from openeye import oechem

    res = oechem.OEAtomGetResidue(oeatom)
    return (
        oeatom.GetName().strip(),
        res.GetChainID(),
        res.GetResidueNumber(),
        res.GetInsertCode(),
        res.GetName().strip(),
    )


def map_indices_to_atoms(indices: list[int], ordered_atoms: list[Any]) -> list[Any]:
    """Map OpenEye atom indices to ChimeraX atoms by position.

    :param indices: OpenEye atom indices returned by the selection engine.
    :param ordered_atoms: ChimeraX atoms in the order they were written to PDB,
        i.e. ``list(structure.atoms)``.
    :returns: The ChimeraX atoms at those indices, skipping any index that falls
        outside ``ordered_atoms`` (defensive against count mismatch).
    """
    n = len(ordered_atoms)
    return [ordered_atoms[i] for i in indices if 0 <= i < n]


def structure_to_oemol(structure: Any) -> tuple["oechem.OEGraphMol", list[Any]]:
    """Convert a ChimeraX AtomicStructure to an OEGraphMol via a temp PDB.

    :param structure: A ChimeraX ``AtomicStructure``.
    :returns: ``(oemol, ordered_atoms)`` where ``ordered_atoms`` is the list of
        ChimeraX atoms in PDB-write order, aligned with the OEMol's atom indices.
    :raises ValueError: If the structure cannot be read back into an OEMol, or
        the OEMol atom count does not match the structure's atom count.
    """
    from openeye import oechem

    ordered_atoms = list(structure.atoms)

    fd, path = tempfile.mkstemp(suffix=".pdb", prefix="pysel_")
    os.close(fd)
    try:
        # ChimeraX's PDB writer; importing lazily keeps this module importable
        # for the pure-mapping unit tests outside ChimeraX.
        from chimerax.pdb import save_pdb

        save_pdb(structure.session, path, models=[structure])

        ifs = oechem.oemolistream()
        if not ifs.open(path):
            raise ValueError(f"Could not open temporary PDB {path!r} for reading.")
        ifs.SetFormat(oechem.OEFormat_PDB)
        oemol = oechem.OEGraphMol()
        if not oechem.OEReadMolecule(ifs, oemol):
            ifs.close()
            raise ValueError("OpenEye could not read the structure's PDB.")
        ifs.close()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass

    if oemol.NumAtoms() != len(ordered_atoms):
        raise ValueError(
            "Atom count mismatch after PDB round-trip "
            f"(ChimeraX {len(ordered_atoms)} vs OpenEye {oemol.NumAtoms()}); "
            "cannot map selection reliably."
        )
    return oemol, ordered_atoms
```

**Verification note for the implementer:** confirm the ChimeraX PDB save entry point before relying on it. The command path `save <file> models #N` is known-good; this module uses the library function `chimerax.pdb.save_pdb(session, path, models=[...])`. If `save_pdb`'s signature differs in this ChimeraX build, fall back to `from chimerax.core.commands import run; run(structure.session, f'save {path} models #{structure.id_string}')`. This is verified live in Task 5; the unit tests here do not exercise `structure_to_oemol`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests/test_convert.py -v`
Expected: PASS (4 tests). `structure_to_oemol` is not unit-tested (needs ChimeraX) and is covered by Task 5.

- [ ] **Step 5: Lint and type-check**

Run: `cd /Users/johnss51/Development/chimera/pysel && ruff check src/convert.py && mypy src/convert.py`
Expected: no errors.

- [ ] **Step 6: Commit**

```bash
cd /Users/johnss51/Development/chimera/pysel
git add src/convert.py tests/test_convert.py
git commit -m "Add structure-to-OEMol conversion and atom mapping with tests"
```

---

## Task 4: Command layer (`src/cmd.py`)

**Files:**
- Create: `src/cmd.py`

The command is the only module that touches the live ChimeraX session, so it is validated via the manual smoke test (Task 5) rather than headless unit tests. Keep it thin: resolve targets, call `convert` + `engine`, set selection, log, raise `UserError` on failure.

- [ ] **Step 1: Implement `src/cmd.py`**

Create `src/cmd.py`:

```python
"""The `pyselect` / `pysel` ChimeraX command.

Evaluates a PyMOL-style selection string with oeselect and replaces the current
selection with the matching atoms.
"""

from __future__ import annotations

from typing import Any


def pyselect(session, selection: str, structures=None) -> None:
    """Select atoms matching a PyMOL-style selection string.

    :param session: The ChimeraX session.
    :param selection: PyMOL-style selection string (rest of the command line).
    :param structures: Optional AtomicStructures to restrict the search to;
        defaults to all open atomic structures.
    :raises UserError: If there are no structures, the selection is invalid, or
        the OpenEye toolkits/license are unavailable.
    """
    from chimerax.core.errors import UserError

    if not selection or not selection.strip():
        raise UserError("pyselect: provide a selection string, e.g. 'pysel protein and chain A'.")

    if structures is None:
        from chimerax.atomic import all_atomic_structures

        structures = all_atomic_structures(session)

    if not structures:
        raise UserError("pyselect: no atomic structures are open.")

    try:
        from . import convert, engine
    except ImportError as exc:  # pragma: no cover - exercised only inside ChimeraX
        raise UserError(f"pyselect: could not load selection modules: {exc}") from exc

    try:
        import oeselect  # noqa: F401
        from openeye import oechem  # noqa: F401
    except ImportError as exc:
        raise UserError(
            "pyselect requires the OpenEye toolkits and oeselect. Install them into "
            "ChimeraX's Python (they are declared as bundle dependencies) and ensure "
            "OE_LICENSE points at a valid license."
        ) from exc

    matched_atoms: list[Any] = []
    for structure in structures:
        try:
            oemol, ordered_atoms = convert.structure_to_oemol(structure)
        except ValueError as exc:
            session.logger.warning(f"pyselect: skipping {structure}: {exc}")
            continue
        try:
            indices = engine.selected_indices(oemol, selection)
        except ValueError as exc:
            # A parse error is the same for every structure; fail fast.
            raise UserError(f"pyselect: {exc}") from exc
        matched_atoms.extend(convert.map_indices_to_atoms(indices, ordered_atoms))

    _set_selection(session, matched_atoms)
    session.logger.info(f"pyselect: selected {len(matched_atoms)} atom(s) matching {selection!r}.")


def _set_selection(session, atoms: list[Any]) -> None:
    """Replace the current selection with the given ChimeraX atoms.

    :param session: The ChimeraX session.
    :param atoms: ChimeraX Atom objects to select.
    """
    session.selection.clear()
    if not atoms:
        return
    from chimerax.atomic import Atoms

    Atoms(atoms).selected = True


def _build_desc():
    """Build the CmdDesc for pyselect (deferred so imports stay lazy)."""
    from chimerax.atomic import AtomicStructuresArg
    from chimerax.core.commands import CmdDesc, RestOfLine

    return CmdDesc(
        required=[("selection", RestOfLine)],
        keyword=[("structures", AtomicStructuresArg)],
        synopsis="Select atoms using a PyMOL-style oeselect selection string.",
    )


pyselect_desc = _build_desc()
```

**Argument-order note:** `RestOfLine` consumes the remainder of the command line as the selection text, so `pysel protein and chain A` passes `"protein and chain A"` as `selection`. The optional `structures` keyword is therefore given as `pysel structures #1 ...` only if needed; in normal use the user just types the selection. If `RestOfLine` greedily captures a trailing `structures` keyword, document that restricting to structures uses `select`-style model spec instead; for v1 the all-structures default is the primary path.

- [ ] **Step 2: Syntax-check the module**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -c "import ast; ast.parse(open('src/cmd.py').read()); print('cmd.py parses')"`
Expected: `cmd.py parses`. (Cannot import directly — it imports `chimerax` — but the AST parse catches syntax errors.)

- [ ] **Step 3: Lint and type-check**

Run: `cd /Users/johnss51/Development/chimera/pysel && ruff check src/cmd.py src/__init__.py && mypy --ignore-missing-imports src/cmd.py`
Expected: no errors.

- [ ] **Step 4: Commit**

```bash
cd /Users/johnss51/Development/chimera/pysel
git add src/cmd.py
git commit -m "Add pyselect/pysel command layer"
```

---

## Task 5: Build, install into ChimeraX, and smoke-test

**Files:**
- Create: `tasks.py`, `.pre-commit-config.yaml`

This task validates the whole pipeline in real ChimeraX, including `structure_to_oemol` (the only code not covered by unit tests).

- [ ] **Step 1: Write `tasks.py` (ChimeraX dev workflow)**

Create `tasks.py`:

```python
import os
import sys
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
```

- [ ] **Step 2: Write `.pre-commit-config.yaml`**

Create `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        args: ['--maxkb=1000']

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        args: [--ignore-missing-imports]
        pass_filenames: false
        entry: mypy src/
```

- [ ] **Step 3: Install the bundle into ChimeraX**

```bash
cd /Users/johnss51/Development/chimera/pysel
export HOME=/tmp/_pysel_cxhome && mkdir -p $HOME
/Users/johnss51/Applications/ChimeraX-1.11.1.app/Contents/MacOS/ChimeraX --nogui --silent --cmd "devel install . ; exit" 2>&1 | tail -40
```

Expected: build output ending in a successful install of `ChimeraX-Pysel` (and resolution of `oeselect` / `openeye-toolkits`). If dependency download fails behind the proxy, export the proxy vars (top of plan) and retry, or pre-install with `ChimeraX -m pip install oeselect openeye-toolkits`.

If the build fails on the `[tool.chimerax]` schema, re-check Task 1 Step 3 against the error and the verified schema (commands need `category` + `description`).

- [ ] **Step 4: Smoke-test the command end-to-end in ChimeraX**

```bash
cd /Users/johnss51/Development/chimera/pysel
export HOME=/tmp/_pysel_cxhome && mkdir -p $HOME
export OE_LICENSE=/Users/johnss51/Support/openeye/oe_license.txt
/Users/johnss51/Applications/ChimeraX-1.11.1.app/Contents/MacOS/ChimeraX --nogui --silent --cmd "open 2gbp ; pysel protein and chain A ; info atoms sel ; exit" 2>&1 | tail -30
```

Expected: log line `pyselect: selected N atom(s) matching 'protein and chain A'.` with N > 0 (for 2GBP, `protein` matched 2348 of 2575 atoms in validation), and `info atoms sel` reporting the same count of selected atoms. Confirm a second selection narrows/changes the set, e.g. add `; pysel backbone` and verify the count drops (~1236 for 2GBP backbone).

- [ ] **Step 5: Run the full unit suite once more**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests -v`
Expected: all tests PASS (version + engine + convert).

- [ ] **Step 6: Commit**

```bash
cd /Users/johnss51/Development/chimera/pysel
git add tasks.py .pre-commit-config.yaml
git commit -m "Add invoke tasks and pre-commit config; verified bundle in ChimeraX"
```

---

## Task 6: README and final polish

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Rewrite `README.md`**

Overwrite `README.md`:

```markdown
# ChimeraX-Pysel

PyMOL-style atom selections for [UCSF ChimeraX](https://www.rbvi.ucsf.edu/chimerax/),
powered by [`oeselect`](https://pypi.org/project/oeselect/) and the OpenEye Toolkits.

Adds the `pyselect` command (alias `pysel`) that evaluates a PyMOL-like
selection string and selects the matching atoms in the viewer.

```
pysel protein and chain A
pyselect ligand around 5
pysel backbone and not chain B
```

## Requirements

- ChimeraX 1.11+ (bundled Python 3.11).
- OpenEye Toolkits (`openeye-toolkits`) and `oeselect` — installed automatically
  as bundle dependencies on install.
- A valid OpenEye license. Set `OE_LICENSE` to your license file before launching
  ChimeraX (e.g. `export OE_LICENSE=/path/to/oe_license.txt`).

## Installation (development)

From a checkout, install into ChimeraX:

```bash
invoke install
# equivalent to:
# ChimeraX --nogui --cmd "devel install /path/to/pysel ; exit"
```

If dependency resolution fails behind a proxy, pre-install the engine:

```bash
ChimeraX -m pip install oeselect openeye-toolkits
```

## Usage

Open a structure, then run a selection. The command replaces the current
selection with the matching atoms and logs how many were selected:

```
open 2gbp
pysel protein and chain A
```

Selection syntax is PyMOL-style as implemented by `oeselect` (`elem C`,
`chain A`, `backbone`, `protein`, `ligand around 5`, boolean `and`/`or`/`not`,
etc.). Note element selection uses `elem`, not `element`.

## Development

Run the unit tests (requires `oeselect` + `openeye` + a license; a `.venv`
built on an interpreter that can import them is used):

```bash
invoke test
```

The unit suite covers the selection-engine wrapper and the atom-index mapping.
The structure→molecule conversion and the live selection are verified by a
manual smoke test in ChimeraX:

```bash
ChimeraX --nogui --cmd "open 2gbp ; pysel protein and chain A ; info atoms sel ; exit"
```

## How it works

1. The target ChimeraX `AtomicStructure` is written to a temporary PDB with
   ChimeraX's own writer.
2. The PDB is read back into an OpenEye `OEGraphMol`. Both writers preserve atom
   order, so OpenEye atom *i* corresponds to ChimeraX atom *i*.
3. `oeselect.select(oemol, text)` returns the matching OpenEye atom indices.
4. Those indices are mapped back to ChimeraX atoms by position and selected.

## License

MIT — see [LICENSE](LICENSE).
```

- [ ] **Step 2: Run ruff format across the project**

Run: `cd /Users/johnss51/Development/chimera/pysel && ruff format src tests tasks.py && ruff check src tests tasks.py`
Expected: files formatted; no lint errors.

- [ ] **Step 3: Final test run**

Run: `cd /Users/johnss51/Development/chimera/pysel && .venv/bin/python -m pytest tests -v`
Expected: all PASS.

- [ ] **Step 4: Commit**

```bash
cd /Users/johnss51/Development/chimera/pysel
git add README.md src tests tasks.py
git commit -m "Rewrite README for ChimeraX bundle; format"
```

---

## Self-review checklist (completed during planning)

- **Spec coverage:** command registration (Task 1, 4), `pyselect`+`pysel` both registered (Task 1 Step 4), structure→OEMol via temp PDB (Task 3), oeselect evaluation (Task 2), map-back + set selection + log count (Task 4), replace-selection semantics (Task 4 `_set_selection`), error handling as `UserError` incl. missing OpenEye/license (Task 4), python-scott layout/tooling (Tasks 1, 5, 6), SWIG scaffold removal (Task 1), unit + manual tests (Tasks 2, 3, 5). All spec sections map to tasks.
- **Placeholder scan:** no TBD/TODO; all code blocks are complete and runnable. The one runtime-verification caveat (`save_pdb` signature) includes an explicit fallback.
- **Type consistency:** `selected_indices(oemol, selection) -> list[int]`, `structure_to_oemol(structure) -> (oemol, ordered_atoms)`, `map_indices_to_atoms(indices, ordered_atoms) -> list`, `oeatom_identity_key(oeatom) -> tuple` are used identically across tasks and tests. Command function `pyselect(session, selection, structures=None)` matches `CmdDesc` (`selection` required RestOfLine, `structures` keyword).
```
