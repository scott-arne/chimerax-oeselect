import re


def test_version_is_first_uncommented_line():
    """__version__ must be the first uncommented line (ChimeraX dynamic-version rule)."""
    import pathlib

    init_text = (pathlib.Path(__file__).parent.parent / "src" / "__init__.py").read_text()
    first_code_line = next(
        line.strip()
        for line in init_text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    )
    match = re.match(r'^__version__ = "(\d+\.\d+\.\d+)"$', first_code_line)
    assert match is not None, (
        "src/__init__.py must define __version__ = \"X.Y.Z\" on its first uncommented line"
    )
