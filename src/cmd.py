"""The `pyselect` / `pysel` ChimeraX command.

Evaluates a PyMOL-style selection string with oeselect and replaces the current
selection with the matching atoms.
"""

from __future__ import annotations

from typing import Any


def _resolve_oe_license(session) -> None:
    """Ensure ``OE_LICENSE`` is set before the OpenEye toolkits are imported.

    An ``OE_LICENSE`` already present in the environment takes precedence; the
    saved bundle setting is used as a fallback. This lets the toolkits be
    licensed even when ChimeraX is launched from the Finder, which does not
    inherit a shell-exported ``OE_LICENSE``.

    :param session: The ChimeraX session.
    """
    import os

    if os.environ.get("OE_LICENSE"):
        return

    from .settings import get_settings

    saved = (get_settings(session).oe_license_path or "").strip()
    if saved:
        os.environ["OE_LICENSE"] = os.path.expanduser(saved)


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
            raise UserError(f"pyselect: could not parse model spec {first!r}: {exc}") from exc
        return list(models), rest.strip()
    return list(all_atomic_structures(session)), text


def pyselect(session, selection: str) -> None:
    """Select atoms matching a PyMOL-style selection string.

    The selection string may begin with a ChimeraX model spec (e.g. ``#1``) to
    restrict the search to those models; otherwise all open atomic structures
    are searched. Everything after an optional leading model spec is treated as
    the PyMOL-style selection text.

    :param session: The ChimeraX session.
    :param selection: Optional leading model spec followed by a PyMOL-style
        selection string (the rest of the command line).
    :raises UserError: If there are no structures, the selection is invalid, or
        the OpenEye toolkits/license are unavailable.
    """
    from chimerax.core.errors import UserError

    structures, text = _split_models_and_selection(session, selection)

    if not text:
        raise UserError("pyselect: provide a selection string, e.g. 'pysel protein and chain A'.")

    if not structures:
        raise UserError("pyselect: no atomic structures are open.")

    try:
        from . import convert, engine
    except ImportError as exc:  # pragma: no cover - exercised only inside ChimeraX
        raise UserError(f"pyselect: could not load selection modules: {exc}") from exc

    _resolve_oe_license(session)

    try:
        import oeselect  # noqa: F401
        from openeye import oechem  # noqa: F401
    except ImportError as exc:
        raise UserError(
            "pyselect requires the OpenEye toolkits and oeselect. Install them into "
            "ChimeraX's Python (they are declared as bundle dependencies). Set the "
            "OpenEye license with 'pysel license <path>' or the OE_LICENSE "
            "environment variable."
        ) from exc

    matched_atoms: list[Any] = []
    for structure in structures:
        try:
            oemol, ordered_atoms = convert.structure_to_oemol(structure)
        except ValueError as exc:
            session.logger.warning(f"pyselect: skipping {structure}: {exc}")
            continue
        try:
            indices = engine.selected_indices(oemol, text)
        except ValueError as exc:
            # A parse error is the same for every structure; fail fast.
            raise UserError(f"pyselect: {exc}") from exc
        matched_atoms.extend(convert.map_indices_to_atoms(indices, ordered_atoms))

    _set_selection(session, matched_atoms)
    session.logger.info(f"pyselect: selected {len(matched_atoms)} atom(s) matching {text!r}.")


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


def pysel_license(session, path: str | None = None) -> None:
    """Show or set the OpenEye license file used by pysel.

    With no argument, reports the effective license path and where it comes
    from. With a path, validates the file exists and saves it persistently so
    future commands set ``OE_LICENSE`` automatically.

    :param session: The ChimeraX session.
    :param path: Optional path to an OpenEye license file.
    :raises UserError: If a path is given but does not point to an existing file.
    """
    import os

    from chimerax.core.errors import UserError

    from .settings import get_settings

    settings = get_settings(session)

    if path is None:
        env = os.environ.get("OE_LICENSE")
        saved = (settings.oe_license_path or "").strip()
        if env:
            session.logger.info(f"pysel: OE_LICENSE is set from the environment: {env}")
        elif saved:
            session.logger.info(f"pysel: OpenEye license (saved setting): {saved}")
        else:
            session.logger.info(
                "pysel: no OpenEye license configured. "
                "Set one with 'pysel license <path>'."
            )
        return

    expanded = os.path.expanduser(path)
    if not os.path.isfile(expanded):
        raise UserError(f"pysel license: no such file: {path!r}")

    settings.oe_license_path = expanded
    session.logger.info(f"pysel: saved OpenEye license path: {expanded}")


def build_desc():
    """Build a fresh CmdDesc for the command.

    ChimeraX forbids reusing a single ``CmdDesc`` instance across more than one
    ``register`` call, so a new instance is built for each command name
    (``pyselect`` and its alias ``pysel``).
    """
    from chimerax.core.commands import CmdDesc, RestOfLine

    return CmdDesc(
        required=[("selection", RestOfLine)],
        synopsis="Select atoms using a PyMOL-style oeselect selection string.",
    )


def build_license_desc():
    """Build a fresh CmdDesc for the ``pysel license`` subcommand."""
    from chimerax.core.commands import CmdDesc
    from chimerax.core.commands.cli import FileNameArg

    return CmdDesc(
        optional=[("path", FileNameArg)],
        synopsis="Show or set the OpenEye license file used by pysel.",
    )
