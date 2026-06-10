__version__ = "0.1.0"

from chimerax.core.toolshed import BundleAPI


class _PyselBundleAPI(BundleAPI):
    """ChimeraX bundle entry point for the pysel selection command."""

    api_version = 1

    @staticmethod
    def register_command(bi, ci, logger):
        """Register the pyselect/pysel command when first invoked.

        :param bi: BundleInfo for this bundle.
        :param ci: CommandInfo for the command being registered.
        :param logger: ChimeraX logger.
        """
        from chimerax.core.commands import register

        from . import cmd

        if ci.name.endswith(" license"):
            register(ci.name, cmd.build_license_desc(), cmd.pysel_license, logger=logger)
        else:
            register(ci.name, cmd.build_desc(), cmd.pyselect, logger=logger)


bundle_api = _PyselBundleAPI()
