"""Convert a ChimeraX AtomicStructure to an OpenEye molecule and map atoms back.

The conversion writes the structure to a temporary PDB using ChimeraX's own
writer and reads it back with oechem. Both writers preserve atom order, so the
i-th OpenEye atom corresponds to the i-th atom in ``structure.atoms``; that
positional correspondence is the mapping. Identity keys (atom name, chain,
residue number, insertion code, residue name) are available on both sides and
are asserted in tests to guard the assumption.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from openeye import oechem


def oeatom_identity_key(oeatom: "oechem.OEAtomBase") -> tuple[str, str, int, str, str]:  # noqa: UP037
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


def structure_to_oemol(structure: Any) -> tuple["oechem.OEGraphMol", list[Any]]:  # noqa: UP037
    """Convert a ChimeraX AtomicStructure to an OEGraphMol via a temp PDB.

    :param structure: A ChimeraX ``AtomicStructure``.
    :returns: ``(oemol, ordered_atoms)`` where ``ordered_atoms`` is the list of
        ChimeraX atoms in PDB-write order, aligned with the OEMol's atom indices.
    :raises ValueError: If the structure cannot be read back into an OEMol, or
        the OEMol atom count does not match the structure's atom count.
    """
    from openeye import oechem

    ordered_atoms = list(structure.atoms)

    fd, path = tempfile.mkstemp(suffix=".pdb", prefix="oeselect_")
    os.close(fd)
    try:
        # ChimeraX's PDB writer; importing lazily keeps this module importable
        # for the pure-mapping unit tests outside ChimeraX.
        from chimerax.pdb import save_pdb

        save_pdb(structure.session, path, models=[structure])

        ifs = oechem.oemolistream()
        if not ifs.open(path):
            ifs.close()
            raise ValueError(f"Could not open temporary PDB {path!r} for reading.")
        ifs.SetFormat(oechem.OEFormat_PDB)
        oemol = oechem.OEGraphMol()
        if not oechem.OEReadMolecule(ifs, oemol):
            ifs.close()
            raise ValueError("OpenEye could not read the structure's PDB.")
        ifs.close()
    finally:
        with contextlib.suppress(OSError):
            os.remove(path)

    if oemol.NumAtoms() != len(ordered_atoms):
        raise ValueError(
            "Atom count mismatch after PDB round-trip "
            f"(ChimeraX {len(ordered_atoms)} vs OpenEye {oemol.NumAtoms()}); "
            "cannot map selection reliably."
        )
    return oemol, ordered_atoms
