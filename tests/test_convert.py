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
    """The OEMol read from PDB exposes residue keys matching the source atoms."""
    from openeye import oechem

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
