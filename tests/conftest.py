import pytest

oechem = pytest.importorskip("openeye.oechem", reason="openeye-toolkits not available")
pytest.importorskip("vallis.chem.select", reason="vallis-chem not available")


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


import pathlib  # noqa: E402
import sys  # noqa: E402

_SRC = pathlib.Path(__file__).parent.parent / "src"

if "chimerax_oeselect_src" not in sys.modules:
    pkg = type(sys)("chimerax_oeselect_src")
    pkg.__path__ = [str(_SRC)]
    sys.modules["chimerax_oeselect_src"] = pkg
