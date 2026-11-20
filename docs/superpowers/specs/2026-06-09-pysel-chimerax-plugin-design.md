# pysel — PyMOL-style selections for ChimeraX

**Date:** 2026-06-09
**Status:** Approved design (pending spec review)

## Summary

Repurpose this repository from a C++/SWIG/OpenEye library scaffold into a
**pure-Python ChimeraX bundle** that registers the `pyselect` command (with
`pysel` as an alias). The user types a PyMOL-style selection string; the bundle
evaluates it with the existing [`oeselect`](https://pypi.org/project/oeselect/)
engine and sets the on-screen ChimeraX selection to the matching atoms.

```
pysel protein and chain A
pyselect ligand around 5
```

## Goals

- Add a `pyselect`/`pysel` command to ChimeraX that accepts a PyMOL-like
  selection string and selects the matching atoms live in the viewer.
- Reuse the existing `oeselect` selection engine — the bundle itself contains
  no selection-parsing logic and no C++.
- Restructure the repository to resemble the `python-scott` cookiecutter layout
  wherever that does not conflict with ChimeraX's mandatory bundle structure.
- Remove all SWIG/C++/OpenEye-build scaffolding left over from the original
  template.

## Non-goals

- No GUI tool/panel — command-line only for the first version.
- No selection algebra modifiers (add/subtract/intersect). The command
  **replaces** the current selection, matching PyMOL's default behavior.
- No bundling of OpenEye libraries or licenses. Both are runtime prerequisites
  the user must already have (and do, on the target machine).
- No support for legacy UCSF Chimera (Python 2.7). Target is ChimeraX only.

## Target environment

- **ChimeraX 1.11.1** at `~/Applications/ChimeraX-1.11.1.app` (bundled Python
  3.11.9). This is the only Chimera-family application installed; legacy UCSF
  Chimera is not present and is explicitly out of scope.
- **`oeselect` 1.3.8** and **`openeye-toolkits` 2025.2.3** are installed in the
  developer's `main` micromamba environment (Python 3.13) and serve as the
  reference engine for unit tests. Both ship as abi3 / py311-compatible
  universal2 wheels, so they install into ChimeraX's Python 3.11 at bundle
  install time.
- An OpenEye license already exists at `~/Support/openeye/oe_license.txt`
  (`OE_LICENSE` is set). It is required at runtime.

## Architecture

### Data flow

For `pysel <selection-text>`:

1. **Resolve targets.** The command resolves which atomic structures to operate
   on: the structures named by an optional `atom-spec` argument, or all open
   atomic structures if none is given.
2. **Convert.** Each ChimeraX `AtomicStructure` is written to a temporary PDB
   file using ChimeraX's own PDB writer, then read back into an OpenEye
   `OEGraphMol` with `oechem`. An atom-mapping table is built that maps each
   OpenEye atom to its originating ChimeraX `Atom`.
3. **Evaluate.** `oeselect.select(oemol, text)` returns the set of matching
   OpenEye atom indices.
4. **Apply.** The matched OpenEye atoms are translated back to ChimeraX `Atom`
   objects via the mapping table. The current selection is cleared and the
   matched atoms have `selected = True` set. A `Selected N atoms` message is
   logged.

### Atom mapping (the key correctness concern)

The round-trip's correctness rests on reliably mapping an OpenEye atom back to
the exact ChimeraX atom it came from. The plan will key the mapping on **PDB
atom-record order**: ChimeraX writes atoms to PDB in a deterministic order, and
`oechem.OEReadMolecule` preserves input atom order, so the *i*-th OpenEye atom
corresponds to the *i*-th ChimeraX atom written. The bundle records the ordered
list of ChimeraX `Atom` objects at write time and indexes into it by OpenEye
atom index.

A secondary verification key (chain id, residue number, insertion code, residue
name, atom name, alternate location) is available from `OEResidue` /
`OEAtomGetResidue` on the OpenEye side and the corresponding ChimeraX `Atom`
properties. The plan will treat order as primary and use the identity key as a
correctness assertion in tests, since order-preservation is the documented
behavior of both writers.

Edge cases the plan must address:

- **Atoms PDB cannot represent / drops** (e.g. atoms ChimeraX's writer skips).
  Map only atoms that survive the round-trip; never let index drift corrupt the
  mapping. If counts diverge, fall back to the identity key.
- **Multiple structures.** Each structure is converted and mapped
  independently; results are unioned into the final selection.
- **Hydrogens and altlocs** — preserved as written by ChimeraX; selection
  semantics follow whatever `oeselect` does with them.

### Modules

All modules live directly under `src/` (ChimeraX installs `src/` as the
`chimerax.pysel` package — see "Repository layout").

| Module | Responsibility | Depends on |
|---|---|---|
| `src/__init__.py` | `BundleAPI` subclass; `register_command` registers `pyselect`; holds `__version__` | `chimerax.core.toolshed.BundleAPI` |
| `src/cmd.py` | Command implementation: `CmdDesc` (optional `structures` AtomSpec arg + `RestOfLine` selection text); orchestrates convert→evaluate→apply; clears + sets selection; logs count; raises `UserError` on bad input | `chimerax.core.commands`, `chimerax.atomic` |
| `src/convert.py` | `structure_to_oemol(structure) -> (oemol, atom_map)` via temp-PDB round-trip; builds and validates the atom map | `chimerax.pdb`, `openeye.oechem` |
| `src/engine.py` | Thin wrapper: `selected_indices(oemol, text) -> set[int]`; isolates `oeselect` so it is mockable; surfaces parse errors as `ValueError` | `oeselect` |

This breakdown keeps each unit independently testable: `engine` and `convert`'s
mapping logic can be exercised outside ChimeraX with real `oeselect`/`oechem`,
while `cmd` is the only module that touches the live ChimeraX session.

### Error handling

All user-facing failures raise `chimerax.core.errors.UserError` (which ChimeraX
renders as a clean message, not a traceback):

- No atomic structure open → "No atomic structures to select from."
- Empty/whitespace selection text → usage hint.
- `oeselect` parse error → "Invalid selection: <message>".
- `openeye` import fails or license missing/invalid → an actionable message
  pointing at `OE_LICENSE` and `pip install openeye-toolkits`. The bundle
  detects this lazily on first command use, not at import time, so the bundle
  still loads cleanly without OpenEye present.

## Repository layout

ChimeraX's build backend (`chimerax.bundle_builder.cx_pep517`) imposes a fixed
structure that partially overrides `python-scott` conventions. The result is a
hybrid: `python-scott`'s tooling and spirit around ChimeraX's mandatory
skeleton.

```
pysel/
    pyproject.toml            # single source of truth; cx_pep517 backend + [tool.chimerax]
    README.md                 # python-scott style, ChimeraX usage
    LICENSE                   # MIT (retained)
    .gitignore                # python-scott gitignore (already ignores .claude)
    .pre-commit-config.yaml   # python-scott (ruff, ruff-format, mypy)
    ruff.toml or [tool.ruff]  # in pyproject (python-scott style)
    tasks.py                  # invoke tasks adapted to ChimeraX dev workflow
    src/                      # installed as the `chimerax.pysel` module
        __init__.py           # BundleAPI + __version__
        cmd.py
        convert.py
        engine.py
        py.typed              # PEP 561 marker
    tests/
        __init__.py
        test_version.py       # python-scott smoke test
        test_engine.py        # oeselect wrapper against real engine
        test_convert.py       # atom-map logic (mocked ChimeraX atoms)
    docs/superpowers/specs/   # this spec
```

### `pyproject.toml` shape

- `[build-system]` → `requires = ["ChimeraX-BundleBuilder"]`,
  `build-backend = "chimerax.bundle_builder.cx_pep517"`.
- `[project]` → `name = "ChimeraX-Pysel"`, `version = "0.1.0"`,
  `dependencies = ["oeselect", "openeye-toolkits"]`, `requires-python`,
  authors, MIT license, `readme`.
- `[tool.chimerax]` → `category`, `min-session-version`, `max-session-version`,
  `[tool.chimerax.command.pyselect]` (description, category) and a `pysel`
  alias. `classifiers` declare the command so ChimeraX registers it.
- `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]` → copied from
  `python-scott` (line-length 120, py310 target, same lint selection),
  adjusted so `mypy` ignores ChimeraX's untyped modules.

### Files to remove (SWIG/C++/OpenEye-build scaffold)

`include/`, `src/pysel.cpp`, `swig/`, `CMakeLists.txt`, `CMakePresets.json`,
`tests/cpp/`, `scripts/build_python.py`, `vrzn.toml`, `python/`,
`.github/workflows/build-wheels.yml`, the original SWIG-oriented
`pyproject.toml`, and the `build/` artifacts directory. (The current
`tests/python/test_pysel.py` and `conftest.py`, which test the removed
`calculate_molecular_weight`, are also removed.)

## Installation & development workflow

- **Dev install into ChimeraX:**
  `ChimeraX --nogui --exit --cmd "devel install . ; exit"` (or `devel install .`
  from the ChimeraX command line). This builds the wheel via `cx_pep517`,
  installs it plus the `oeselect`/`openeye-toolkits` dependencies into
  ChimeraX's Python, and registers the command.
- **`tasks.py`** wraps the common actions (`devel build`, `devel install`,
  `devel clean`, run tests) so contributors do not memorize the ChimeraX
  invocations.

## Testing

- **Unit tests (pytest, run with the `main` env's Python, outside ChimeraX):**
  - `test_engine.py` — `engine.selected_indices` against the real `oeselect`
    engine on small SMILES/PDB-derived `OEGraphMol`s (e.g. count atoms matched
    by `element C`, `protein`, etc.).
  - `test_convert.py` — the OpenEye-index ↔ ChimeraX-atom mapping logic, using
    lightweight fakes for ChimeraX `Atom`/`Structure` and a real `OEGraphMol`
    read from a small fixture PDB, asserting the identity key matches.
  - `test_version.py` — `python-scott` smoke test.
- **Manual smoke test (documented in README):** in ChimeraX, `open 1abc`, run
  `pysel protein and chain A`, confirm the expected atoms highlight and the log
  reports the count. The live-viewer selection step cannot be unit-tested
  headlessly.
- Tests that require `oeselect`/`openeye` are marked so they can be skipped when
  those packages or a license are unavailable.

## Risks & open considerations

- **Atom-map fidelity** is the primary risk; mitigated by order-preservation
  plus an identity-key assertion and a count-mismatch fallback (see "Atom
  mapping").
- **Dependency install into ChimeraX's Python** relies on `oeselect` and
  `openeye-toolkits` resolving py311 wheels at `devel install` time. Verified
  feasible from wheel tags; the README will document the manual `pip` path as a
  fallback if `devel install` dependency resolution misbehaves behind the
  corporate proxy.
- **OpenEye license** must be present at runtime; handled with a clear error.
