"""Deliberately failing test: shows the required `test` check blocking a merge.

This PR is never meant to be merged. Close it once you have seen the gate work.
"""

from factory import __version__


def test_version_is_two_point_oh() -> None:
    # Wrong on purpose: the real version is 0.1.0.
    assert __version__ == "2.0.0"
