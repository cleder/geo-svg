"""The published package matches the packaging decisions."""

from importlib.metadata import metadata, requires

import geo_svg


def test_distribution_is_named_geo_svg() -> None:
    assert metadata("geo-svg")["Name"] == "geo-svg"
    assert geo_svg.__name__ == "geo_svg"


def test_license_is_gpl_3_or_later() -> None:
    assert metadata("geo-svg")["License-Expression"] == "GPL-3.0-or-later"


def test_requires_python_3_12() -> None:
    assert metadata("geo-svg")["Requires-Python"] == ">=3.12"


def test_pygeoif_is_the_only_runtime_dependency() -> None:
    assert [r.split(">")[0] for r in requires("geo-svg") or []] == ["pygeoif"]
