"""Persistent settings for the pysel bundle.

Stores the OpenEye license path so the OpenEye Toolkits can be licensed even
when ChimeraX is launched from the Finder (which does not inherit a shell
``OE_LICENSE``).
"""

from __future__ import annotations

from chimerax.core.settings import Settings


class _PyselSettings(Settings):
    """Bundle settings, persisted immediately on change."""

    AUTO_SAVE = {
        # Absolute path to an OpenEye license file. Empty means "not configured".
        "oe_license_path": "",
    }


def get_settings(session):
    """Return the bundle's settings, creating and caching them on the session.

    :param session: The ChimeraX session.
    :returns: The bundle's :class:`_PyselSettings` instance.
    """
    settings = getattr(session, "_pysel_settings", None)
    if settings is None:
        settings = _PyselSettings(session, "Pysel")
        session._pysel_settings = settings
    return settings
