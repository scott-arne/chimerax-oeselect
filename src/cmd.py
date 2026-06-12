"""The `oeselect` / `oesel` ChimeraX command.

Evaluates a PyMOL-style selection string with oeselect and replaces the current
selection with the matching atoms.
"""

from __future__ import annotations

from typing import Any


def _split_models_and_selection(session, selection: str):
    """Split an optional leading ``#`` model spec from the selection text.

    A PyMOL-style selection never begins with ``#``, so a leading ``#`` token is
    treated as a ChimeraX model specifier and parsed with
    ``AtomicStructuresArg``. When no model spec is present, all open atomic
    structures are searched.

    :param session: The ChimeraX session.
    :param selection: The raw command-line remainder.
    :returns: ``(structures, text)`` where ``structures`` is the list of target
        structures and ``text`` is the remaining PyMOL-style selection string.
    :raises UserError: If a leading model spec is present but matches no models.
    """
    from chimerax.atomic import AtomicStructuresArg, all_atomic_structures
    from chimerax.core.errors import UserError

    text = (selection or "").strip()
    if text.startswith("#"):
        first, _, rest = text.partition(" ")
        try:
            models, _used, _leftover = AtomicStructuresArg.parse(first, session)
        except Exception as exc:
            raise UserError(f"oeselect: could not parse model spec {first!r}: {exc}") from exc
        return list(models), rest.strip()
    return list(all_atomic_structures(session)), text


def oeselect_cmd(session, selection: str) -> None:
    """Select atoms matching a PyMOL-style selection string.

    The selection string may begin with a ChimeraX model spec (e.g. ``#1``) to
    restrict the search to those models; otherwise all open atomic structures
    are searched. Everything after an optional leading model spec is treated as
    the PyMOL-style selection text.

    Named ``oeselect_cmd`` rather than ``oeselect`` so it does not shadow the
    top-level ``oeselect`` engine package this module imports.

    :param session: The ChimeraX session.
    :param selection: Optional leading model spec followed by a PyMOL-style
        selection string (the rest of the command line).
    :raises UserError: If there are no structures, the selection is invalid, or
        the OpenEye toolkits/license are unavailable.
    """
    from chimerax.core.errors import UserError

    structures, text = _split_models_and_selection(session, selection)

    if not text:
        raise UserError("oeselect: provide a selection string, e.g. 'oesel protein and chain A'.")

    if not structures:
        raise UserError("oeselect: no atomic structures are open.")

    try:
        from . import convert, engine
    except ImportError as exc:  # pragma: no cover - exercised only inside ChimeraX
        raise UserError(f"oeselect: could not load selection modules: {exc}") from exc

    from chimerax.oechimera.license import resolve_oe_license

    resolve_oe_license(session)

    try:
        import oeselect  # noqa: F401
        from openeye import oechem  # noqa: F401
    except ImportError as exc:
        raise UserError(
            "oeselect requires the OpenEye toolkits and oeselect. Install them into "
            "ChimeraX's Python (they are declared as bundle dependencies; run "
            "'openeye update' to install openeye-toolkits). Set the OpenEye license "
            "with 'openeye license <path>' or the OE_LICENSE environment variable."
        ) from exc

    matched_atoms: list[Any] = []
    for structure in structures:
        try:
            oemol, ordered_atoms = convert.structure_to_oemol(structure)
        except ValueError as exc:
            session.logger.warning(f"oeselect: skipping {structure}: {exc}")
            continue
        try:
            indices = engine.selected_indices(oemol, text)
        except ValueError as exc:
            # A parse error is the same for every structure; fail fast.
            raise UserError(f"oeselect: {exc}") from exc
        matched_atoms.extend(convert.map_indices_to_atoms(indices, ordered_atoms))

    _set_selection(session, matched_atoms)
    session.logger.info(f"oeselect: selected {len(matched_atoms)} atom(s) matching {text!r}.")


def _set_selection(session, atoms: list[Any]) -> None:
    """Replace the current selection with the given ChimeraX atoms and their bonds.

    Bonds and pseudobonds whose endpoints are both among ``atoms`` are selected
    as well, matching ChimeraX's native ``select`` command (which selects an
    atom set's ``intra_bonds`` and ``intra_pseudobonds``).

    :param session: The ChimeraX session.
    :param atoms: ChimeraX Atom objects to select.
    """
    session.selection.clear()
    if not atoms:
        return
    from chimerax.atomic import Atoms

    atom_collection = Atoms(atoms)
    atom_collection.selected = True
    atom_collection.intra_bonds.selected = True
    atom_collection.intra_pseudobonds.selected = True


def build_desc():
    """Build a fresh CmdDesc for the command.

    ChimeraX forbids reusing a single ``CmdDesc`` instance across more than one
    ``register`` call, so a new instance is built for each command name
    (``oeselect`` and its alias ``oesel``).
    """
    from chimerax.core.commands import CmdDesc, RestOfLine

    return CmdDesc(
        required=[("selection", RestOfLine)],
        synopsis="Select atoms using a PyMOL-style oeselect selection string.",
    )
