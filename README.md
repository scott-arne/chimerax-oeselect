# ChimeraX-OESelect

PyMOL-style atom selections for [UCSF ChimeraX](https://www.rbvi.ucsf.edu/chimerax/)
using [`vallis-chem`](https://pypi.org/project/vallis-chem/) and the OpenEye Toolkits.

ChimeraX-OESelect adds the `oeselect` command (and the short alias `oesel`) to
ChimeraX. You type a selection in the familiar PyMOL style, and the matching
atoms and the bonds between them are selected in the viewer. This lets you use
PyMOL selection habits inside ChimeraX without translating them into ChimeraX's
own selection syntax.

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [First selection](#first-selection)
- [Writing selections](#writing-selections)
- [Choosing which structures to search](#choosing-which-structures-to-search)
- [Managing the OpenEye license](#managing-the-openeye-license)
- [Command reference](#command-reference)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Requirements

- UCSF ChimeraX 1.11 or newer.
- A valid OpenEye license. The OpenEye Toolkits will not run without one. If you
  work with OpenEye software you already have a license file (often named
  `oe_license.txt`); see [Managing the OpenEye license](#managing-the-openeye-license).
- Network access to install the OpenEye Toolkits the first time (or a local copy
  of the toolkit wheels). The installation step handles this for you.

The OpenEye Toolkits and the companion bundle that manages them
([ChimeraX-OEChimera](https://github.com/scott-arne/chimerax-oechimera)) are installed automatically as
dependencies; you do not need to install them by hand.

## Installation

Install the bundle into ChimeraX from a checkout of this repository. From a
terminal, in the directory that contains this README, run:

```bash
invoke install
```

That single command builds the bundle, installs it into ChimeraX, and pulls in
its dependencies (vallis-chem, the OpenEye Toolkits, and the OEChimera helper
bundle) from the correct package sources.

If ChimeraX already has this version of the bundle, run
`toolshed uninstall ChimeraX-OESelect` in ChimeraX first: reinstalling the same
version skips the dependencies.

Once it finishes, start ChimeraX. The `oeselect` and `oesel` commands are now
available in the ChimeraX command line at the bottom of the window.

If you prefer to install from inside a running ChimeraX instead, type the
following in the ChimeraX command line, replacing the path with the location of
this repository on your machine:

```
cd /path/to/chimerax-oeselect
devel install .
```

## First selection

Open a structure and make your first selection. Type each line into the ChimeraX
command line:

```
open 2gbp
oeselect protein and chain A
```

Chain A of the protein is now highlighted in the viewer, and the ChimeraX log
reports how many atoms were selected, in the form:

```
oeselect: selected N atom(s) matching 'protein and chain A'.
```

Selecting with `oeselect` behaves like ChimeraX's own `select` command: it
replaces the current selection, and it selects both the atoms and the bonds
between them. You can then act on the selection with any ChimeraX command, for
example to colour it:

```
color sel orange
```

## Writing selections

Selections use the PyMOL-style syntax provided by `vallis.chem.select`. A few
building blocks cover most needs:

| Selection | Meaning |
| --- | --- |
| `protein` | all protein atoms |
| `ligand` | all ligand atoms |
| `chain A` | every atom in chain A |
| `elem C` | every carbon atom |
| `backbone` | protein backbone atoms |
| `ligand around 5` | atoms within 5 angstroms of the ligand |

Combine them with the boolean operators `and`, `or`, and `not`:

```
oeselect protein and chain A
oeselect ligand or chain B
oeselect backbone and not chain B
oeselect elem C and not elem H
```

A practical example: select the residues lining a binding site by taking
everything within 5 angstroms of the ligand, then removing the ligand itself:

```
open 2gbp
oeselect ligand around 5 and not ligand
```

A note on element names: use `elem`, not `element`. For example `oeselect elem C`
selects carbon atoms; `oeselect element C` is not valid and reports a parse
error.

The short alias `oesel` is interchangeable with `oeselect` everywhere:

```
oesel ligand around 5
```

## Choosing which structures to search

By default, `oeselect` searches every open atomic structure. To limit a
selection to particular models, begin the selection with a ChimeraX model
specifier such as `#1`:

```
oeselect #1 chain A
oesel #1,2 protein
```

Here `#1 chain A` selects chain A in model 1 only, and `#1,2 protein` selects
protein atoms in models 1 and 2. Anything after the model specifier is treated
as the PyMOL-style selection text. When no model specifier is given, all open
structures are searched.

## Managing the OpenEye license

The OpenEye Toolkits require a license file. You can provide it in either of two
ways.

The simplest approach is to tell ChimeraX where your license file is, once. In
the ChimeraX command line, run:

```
openeye license /path/to/oe_license.txt
```

The path is saved and reused automatically every time you use `oeselect`,
including in future ChimeraX sessions and when ChimeraX is launched from the
Finder or Start menu. To check the current setting, run `openeye license` with
no argument:

```
openeye license
```

Alternatively, set the `OE_LICENSE` environment variable in your shell before
launching ChimeraX. If `OE_LICENSE` is set in the environment, it takes
precedence over the saved setting.

To confirm the toolkits are installed and licensed at any time, run:

```
openeye
```

This reports the installed OpenEye Toolkits version and whether a license was
found.

## Command reference

| Command | Description |
| --- | --- |
| `oeselect <selection>` | Select atoms (and the bonds between them) matching a PyMOL-style selection. |
| `oesel <selection>` | Short alias for `oeselect`. |
| `oeselect #N <selection>` | Restrict the selection to model(s) `#N` (for example `#1` or `#1,2`). |
| `openeye` | Report the OpenEye Toolkits version and license status. |
| `openeye license [path]` | Show, or set, the OpenEye license file path. |
| `openeye update [version]` | Install or upgrade the OpenEye Toolkits. |

The `openeye` commands are provided by the companion
[ChimeraX-OEChimera](https://github.com/scott-arne/chimerax-oechimera) bundle, which is installed
automatically alongside ChimeraX-OESelect.

## Troubleshooting

**"oeselect requires the OpenEye toolkits and vallis-chem."**
The OpenEye Toolkits or vallis-chem are not installed or cannot be imported. Run
`openeye update` in the ChimeraX command line to install the toolkits; if
vallis-chem is missing, run `toolshed uninstall ChimeraX-OESelect` in ChimeraX
and then [install](#installation) the bundle again (reinstalling over the same
bundle version does not install dependencies). Then try the selection again.

**Selections run but nothing appears licensed, or the toolkits report no
license.**
Set your license file with `openeye license /path/to/oe_license.txt`, then run
`openeye` to confirm the license is found. If you set `OE_LICENSE` in your
environment instead, make sure it points to a valid file and relaunch ChimeraX.

**"Failed to parse selection: ..."**
The selection text is not valid PyMOL-style syntax. Check the operators and
keywords against [Writing selections](#writing-selections). A common cause is
using `element` instead of `elem`.

**"oeselect: no atomic structures are open."**
Open a structure first (for example `open 2gbp` or `open` with a local file),
then run the selection.

## License

MIT. See [LICENSE](LICENSE).
