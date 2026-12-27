"""Thin wrapper around the vallis-chem selection engine.

Isolating ``vallis.chem.select`` here keeps the dependency in one place and makes the
selection step easy to test and to mock.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from openeye import oechem


def selected_indices(oemol: "oechem.OEMolBase", selection: str) -> list[int]:  # noqa: UP037
    """Return the OpenEye atom indices matching a PyMOL-style selection.

    :param oemol: The molecule to evaluate the selection against.
    :param selection: A PyMOL-style selection string (e.g. ``"protein and chain A"``).
    :returns: Atom indices (``atom.GetIdx()`` values) matching the selection.
    :raises ValueError: If ``selection`` is blank or cannot be parsed.
    """
    if not selection or not selection.strip():
        raise ValueError("Empty selection string.")

    from vallis.chem import select

    # select.select raises ValueError("Failed to parse selection: ...") on bad input.
    return list(select.select(oemol, selection))
