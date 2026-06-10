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
- The OpenEye Toolkits (`openeye-toolkits`) and `oeselect`, installed into
  ChimeraX's Python. These are **not** on public PyPI: `openeye-toolkits` is
  distributed through OpenEye's own package index, and `oeselect` is built
  against it. See [Installation](#installation).
- A valid OpenEye license. Set `OE_LICENSE` to your license file before
  launching ChimeraX, e.g. `export OE_LICENSE=/path/to/oe_license.txt`.

## Installation

Because the OpenEye dependencies are not on public PyPI, install them into
ChimeraX's Python first, then install the bundle.

1. Make the OpenEye packages available to ChimeraX's pip. Either configure pip
   with access to an OpenEye package index, e.g.

   ```bash
   ChimeraX -m pip install --extra-index-url <OPENEYE_INDEX_URL> oeselect openeye-toolkits
   ```

   or install them from local wheels you already have:

   ```bash
   ChimeraX -m pip install /path/to/openeye_toolkits-*.whl /path/to/oeselect-*.whl
   ```

2. Install the bundle from a checkout (this also registers the commands):

   ```bash
   invoke install
   # equivalent to:
   # ChimeraX --nogui --cmd "devel install /path/to/pysel ; exit"
   ```

If the OpenEye packages are not installed, the `pyselect` command reports a
clear error telling you what to install rather than failing with a traceback.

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

By default the command searches all open atomic structures. To restrict it to
particular models, begin the selection with a ChimeraX model spec, e.g.
`pysel #1 chain A` or `pysel #1,2 protein`.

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
ChimeraX --nogui --cmd "open 2gbp ; pysel protein and chain A ; info atoms sel ; exit"
```

This project follows the `python-scott` conventions (src layout, `ruff`,
`mypy`, `pytest`, `invoke` tasks, pre-commit) within the structure required by
ChimeraX's bundle builder, which installs the contents of `src/` as the
`chimerax.pysel` module.

## How it works

1. The target ChimeraX `AtomicStructure` is written to a temporary PDB with
   ChimeraX's own writer.
2. The PDB is read back into an OpenEye `OEGraphMol`. Both writers preserve atom
   order, so OpenEye atom *i* corresponds to ChimeraX atom *i*.
3. `oeselect.select(oemol, text)` returns the matching OpenEye atom indices.
4. Those indices are mapped back to ChimeraX atoms by position and selected.

## License

MIT — see [LICENSE](LICENSE).
