__version__ = "0.2.0"

from chimerax.core.toolshed import BundleAPI


class _OESelectBundleAPI(BundleAPI):
    """ChimeraX bundle entry point for the oeselect selection command."""

    api_version = 1

    @staticmethod
    def register_command(bi, ci, logger):
        """Register the oeselect/oesel command when first invoked.

        :param bi: BundleInfo for this bundle.
        :param ci: CommandInfo for the command being registered.
        :param logger: ChimeraX logger.
        """
        from chimerax.core.commands import register

        from . import cmd

        register(ci.name, cmd.build_desc(), cmd.oeselect_cmd, logger=logger)


bundle_api = _OESelectBundleAPI()
