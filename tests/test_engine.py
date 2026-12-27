import pytest

pytestmark = pytest.mark.openeye


def test_selected_indices_returns_carbon_atom_indices(aspirin):
    """`elem C` returns exactly the carbon atom indices, as a list of ints."""
    from chimerax_oeselect_src import engine

    result = engine.selected_indices(aspirin, "elem C")
    expected = sorted(a.GetIdx() for a in aspirin.GetAtoms() if a.GetAtomicNum() == 6)
    assert isinstance(result, list)
    assert all(isinstance(i, int) for i in result)
    assert sorted(result) == expected


def test_selected_indices_chain_selection(dipeptide_mol):
    """`chain A` selects the 5 ALA atoms in the dipeptide."""
    from chimerax_oeselect_src import engine

    result = engine.selected_indices(dipeptide_mol, "chain A")
    assert sorted(result) == [0, 1, 2, 3, 4]


def test_invalid_selection_raises_valueerror(aspirin):
    """A malformed selection raises ValueError with the parser message."""
    from chimerax_oeselect_src import engine

    with pytest.raises(ValueError, match="Failed to parse selection"):
        engine.selected_indices(aspirin, "this is not (( valid")


def test_empty_selection_raises_valueerror(aspirin):
    """Whitespace-only selection text raises ValueError before calling vallis.chem.select."""
    from chimerax_oeselect_src import engine

    with pytest.raises(ValueError):
        engine.selected_indices(aspirin, "   ")
