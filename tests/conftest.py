import pytest

from tests.fakes import FakeExporter


@pytest.fixture(name="exporter")
def fixture_exporter():
    """An exporter that only remembers the calls."""
    return FakeExporter()
