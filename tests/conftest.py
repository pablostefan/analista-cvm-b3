import pytest

from ingestao.db import abrir


@pytest.fixture
def con(tmp_path):
    """Banco SQLite temporário, fechado ao fim do teste."""
    c = abrir(tmp_path / "t.db")
    yield c
    c.close()
