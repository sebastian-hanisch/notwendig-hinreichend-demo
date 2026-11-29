"""Kopierte Hilfsmodule stimmen mit ihrer Quelle überein, falls die Quelle im Nachbarordner liegt (in der CI wird übersprungen)."""

from pathlib import Path

import pytest

import nuh_rng

ROOT = Path(__file__).resolve().parent.parent
COPIES = {
    "nuh_rng.py": ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py",
    "modul_frisch.py": ROOT.parent / "taktik-muster-demo" / "modul_frisch.py",
}


@pytest.mark.parametrize("name", list(COPIES))
def test_kopie_gleich_der_quelle_falls_vorhanden(name):
    source = COPIES[name]
    if not source.exists():
        pytest.skip(f"Quelle {source} liegt nicht vor")
    assert (ROOT / name).read_text(encoding="utf-8") == source.read_text(encoding="utf-8")


def test_splitmix64_bekannte_folge():
    """Bekannte Ausgaben von SplitMix64 zum Zufalls-Seed 0 (Referenzfolge des Verfahrens)."""
    rng = nuh_rng.SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
