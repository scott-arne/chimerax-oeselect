# ChimeraX-OESelect

PyMOL-style atom selections for [UCSF ChimeraX](https://www.rbvi.ucsf.edu/chimerax/),
powered by [`oeselect`](https://pypi.org/project/oeselect/) and the OpenEye Toolkits.

Adds the `oeselect` command (alias `oesel`) that evaluates a PyMOL-like
selection string and selects the matching atoms in the viewer.

```
oeselect protein and chain A
oesel ligand around 5
oeselect backbone and not chain B
```

## Requirements

- ChimeraX 1.11+ (bundled Python 3.11).
- The bundle's dependencies, installed into ChimeraX's Python:
  [`oeselect`](https://pypi.org/project/oeselect/) (public PyPI) and
  `openeye-toolkits` (served from OpenEye's package index, not public PyPI).
  See [Installation](#installation).
- A valid OpenEye license. Either set the `OE_LICENSE` environment variable, or
  configure it once inside ChimeraX with `openeye license /path/to/oe_license.txt`
  (provided by the [`ChimeraX-OEChimera`](../oechimera) dependency; persisted
  across sessions, and used even when ChimeraX is launched from the Finder). An
  `OE_LICENSE` already set in the environment takes precedence.

## Installation

Install the bundle from a checkout with the provided `invoke` task, which also
registers the commands and installs the dependencies:

```bash
invoke install
```

`invoke install` sets `PIP_EXTRA_INDEX_URL` to OpenEye's package index
(`https://pypi.anaconda.org/OpenEye/simple`) so ChimeraX's pip can resolve
`openeye-toolkits` (from that index) and `oeselect` (from PyPI) automatically.

To install without the task, expose the OpenEye index to ChimeraX's pip
yourself, then run `devel install`. ChimeraX builds the bundle from the current
working directory, so `cd` into the checkout first:

```bash
export PIP_EXTRA_INDEX_URL=https://pypi.anaconda.org/OpenEye/simple
cd /path/to/oeselect
ChimeraX --nogui --cmd "cd /path/to/oeselect ; devel install . ; exit"
```

If you already have the OpenEye wheels locally (e.g. behind a restricted
network), install them into ChimeraX's Python first instead:

```bash
ChimeraX -m pip install /path/to/openeye_toolkits-*.whl /path/to/oeselect-*.whl
```

If the OpenEye packages are unavailable at runtime, the `oeselect` command
reports a clear error telling you what to install rather than failing with a
traceback.

## Usage

Open a structure, then run a selection. The command replaces the current
selection with the matching atoms (and the bonds between them) and logs how many
atoms were selected:

```
open 2gbp
oeselect protein and chain A
```

Selection syntax is PyMOL-style as implemented by `oeselect` (`elem C`,
`chain A`, `backbone`, `protein`, `ligand around 5`, boolean `and`/`or`/`not`,
etc.). Note element selection uses `elem`, not `element`.

By default the command searches all open atomic structures. To restrict it to
particular models, begin the selection with a ChimeraX model spec, e.g.
`oeselect #1 chain A` or `oesel #1,2 protein`.

### OpenEye license

The OpenEye Toolkits require a license, managed by the
[`ChimeraX-OEChimera`](../oechimera) dependency. Point it at your license file
once:

```
openeye license /path/to/oe_license.txt
```

The path is saved and applied automatically on later commands (it is set before
the toolkits are imported, so it works for Finder-launched ChimeraX). Run
`openeye license` with no argument to see the current value. If `OE_LICENSE` is
already set in the environment, it takes precedence over the saved setting.

## Development

Run the unit tests (requires `oeselect` + `openeye` + a license; the project
`.venv` is built on an interpreter that can import them):

```bash
invoke test
```

The unit suite covers the selection-engine wrapper and the atom-index mapping.
The structure-to-molecule conversion and the live selection are verified by a
manual smoke test in ChimeraX:

```bash
ChimeraX --nogui --cmd "open 2gbp ; oeselect protein and chain A ; info atoms sel ; exit"
```

This project follows the `python-scott` conventions (src layout, `ruff`,
`mypy`, `pytest`, `invoke` tasks, pre-commit) within the structure required by
ChimeraX's bundle builder, which installs the contents of `src/` as the
`chimerax.oeselect` module.

## How it works

1. The target ChimeraX `AtomicStructure` is written to a temporary PDB with
   ChimeraX's own writer.
2. The PDB is read back into an OpenEye `OEGraphMol`. Both writers preserve atom
   order, so OpenEye atom *i* corresponds to ChimeraX atom *i*.
3. `oeselect.select(oemol, text)` returns the matching OpenEye atom indices.
4. Those indices are mapped back to ChimeraX atoms by position and selected,
   along with the bonds between them.

## License

MIT — see [LICENSE](LICENSE).
