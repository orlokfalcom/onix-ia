import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from core import executar_fluxo

def test_fluxo():
    r = executar_fluxo("teste")
    assert r["ok"] is True

if __name__ == "__main__":
    test_fluxo()
    print("test_core: OK")
