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


def build_desc():
    """Build a fresh CmdDesc for the command.

    ChimeraX forbids reusing a single ``CmdDesc`` instance across more than one
    ``register`` call, so a new instance is built for each command name
    (``pyselect`` and its alias ``pysel``).
    """
    from chimerax.atomic import AtomicStructuresArg
    from chimerax.core.commands import CmdDesc, RestOfLine

    return CmdDesc(
        required=[("selection", RestOfLine)],
        keyword=[("structures", AtomicStructuresArg)],
        synopsis="Select atoms using a PyMOL-style oeselect selection string.",
    )
