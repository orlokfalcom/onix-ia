#!/usr/bin/env python3
"""
ONIX Skill — Reconhecimento & Cadastro Biométrico de Voz (voice_biometrics.py)

Implementa cadastro de voz (voiceprint enrollment), verificação 1:1 e
identificação de falante 1:N em 100% Python stdlib (SQLite + álgebra vetorial
espectral), integrando-se à Web Audio API do Painel Web da ONIX e a arquivos
WAV locais sem dependências externas.

Como funciona:
1. O navegador (ou leitor WAV local) extrai um vetor de 32 características
   espectrais da voz do usuário (energia por bandas de frequência, centroide
   espectral e perfil tonal);
2. `cadastrar_voz()` normaliza o vetor (norma L2) e armazena/refina a média
   incremental da impressão vocal em `memory/voice_profiles.db`;
3. `verificar_voz()` e `identificar_falante()` comparam a voz recebida via
   similaridade de cosseno (threshold padrão: 0.84).

Uso CLI:
  python3 skills/voice_biometrics.py list
  python3 skills/voice_biometrics.py test
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import math
import sqlite3
import struct
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any, Optional, Sequence

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
VOICE_DB = MEMORY_DIR / "voice_profiles.db"
DEFAULT_THRESHOLD = 0.84
MIN_VECTOR_DIM = 8
MAX_VECTOR_DIM = 128


def _normalizar_vetor(features: Sequence[float]) -> list[float]:
    """Valida e aplica normalização L2 ao vetor acústico."""
    vals = [float(x) for x in features if math.isfinite(float(x))]
    if len(vals) < MIN_VECTOR_DIM or len(vals) > MAX_VECTOR_DIM:
        raise ValueError(f"Vetor vocal inválido: esperado entre {MIN_VECTOR_DIM} e {MAX_VECTOR_DIM} dimensões.")
    norma = math.sqrt(sum(v * v for v in vals))
    if norma <= 1e-9:
        raise ValueError("Sinal de áudio silencioso ou sem energia suficiente. Fale mais próximo do microfone.")
    return [round(v / norma, 6) for v in vals]


def similaridade_cosseno(v1: Sequence[float], v2: Sequence[float]) -> float:
    """Calcula similaridade de cosseno entre dois vetores vocais normalizados."""
    n = min(len(v1), len(v2))
    if n == 0:
        return 0.0
    dot = sum(float(v1[i]) * float(v2[i]) for i in range(n))
    n1 = math.sqrt(sum(float(v1[i]) ** 2 for i in range(n)))
    n2 = math.sqrt(sum(float(v2[i]) ** 2 for i in range(n)))
    if n1 <= 1e-9 or n2 <= 1e-9:
        return 0.0
    return max(-1.0, min(1.0, dot / (n1 * n2)))


def extrair_assinatura_wav(caminho_wav: Path, bandas: int = 32) -> list[float]:
    """Extrai assinatura energética/espectral de 32 dimensões de um arquivo WAV PCM 16-bit."""
    with wave.open(str(caminho_wav), "rb") as wf:
        n_frames = wf.getnframes()
        sampwidth = wf.getsampwidth()
        n_channels = wf.getnchannels()
        raw = wf.readframes(min(n_frames, 160000))
    if sampwidth != 2 or not raw:
        raise ValueError("Apenas arquivos WAV PCM 16-bit com áudio válido são suportados.")
    total_samples = len(raw) // 2
    amostras = struct.unpack(f"<{total_samples}h", raw)
    if n_channels > 1:
        amostras = amostras[::n_channels]
    bloco = max(1, len(amostras) // bandas)
    vetor: list[float] = []
    for i in range(bandas):
        seg = amostras[i * bloco : (i + 1) * bloco]
        if not seg:
            vetor.append(0.0)
            continue
        rms = math.sqrt(sum(float(s) * float(s) for s in seg) / len(seg))
        zc = sum(1 for j in range(1, len(seg)) if (seg[j - 1] < 0 <= seg[j]) or (seg[j - 1] >= 0 > seg[j]))
        vetor.append(rms * 0.7 + (zc / len(seg)) * 10000.0 * 0.3)
    return _normalizar_vetor(vetor)


class VoiceBiometrics:
    """Gerenciador de cadastro biométrico de voz e identificação de falante."""

    def __init__(self, db_path: Path = VOICE_DB) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> contextlib.closing[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        try:
            conn.execute("PRAGMA busy_timeout = 30000")
            conn.execute("PRAGMA journal_mode = WAL")
        except sqlite3.OperationalError:
            pass
        return contextlib.closing(conn)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS voice_profiles (
                    username TEXT PRIMARY KEY,
                    embedding_json TEXT NOT NULL,
                    passphrase TEXT NOT NULL DEFAULT 'Onix ativar sistema',
                    samples_count INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS voice_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    matched INTEGER NOT NULL,
                    similarity REAL NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def cadastrar_voz(
        self,
        username: str,
        features: Sequence[float],
        passphrase: str = "Onix ativar sistema",
    ) -> dict[str, Any]:
        """Cadastra ou refina (média incremental) a impressão vocal de um usuário."""
        uname = username.strip().lower()
        if not uname:
            raise ValueError("Usuário inválido para cadastro de voz.")
        novo_vec = _normalizar_vetor(features)
        agora = dt.datetime.now().isoformat(timespec="seconds")

        with self._conn() as conn:
            row = conn.execute(
                "SELECT embedding_json, samples_count FROM voice_profiles WHERE username = ?",
                (uname,),
            ).fetchone()
            if row:
                antigo = json.loads(row[0])
                qtd = int(row[1])
                if len(antigo) == len(novo_vec):
                    combinado = [(antigo[i] * qtd + novo_vec[i]) / (qtd + 1) for i in range(len(novo_vec))]
                    vec_final = _normalizar_vetor(combinado)
                    nova_qtd = qtd + 1
                else:
                    vec_final = novo_vec
                    nova_qtd = 1
                conn.execute(
                    "UPDATE voice_profiles SET embedding_json = ?, passphrase = ?, samples_count = ?, updated_at = ? WHERE username = ?",
                    (json.dumps(vec_final), passphrase.strip() or "Onix ativar sistema", nova_qtd, agora, uname),
                )
            else:
                nova_qtd = 1
                conn.execute(
                    "INSERT INTO voice_profiles (username, embedding_json, passphrase, samples_count, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (uname, json.dumps(novo_vec), passphrase.strip() or "Onix ativar sistema", nova_qtd, agora),
                )
            conn.commit()

        return {
            "username": uname,
            "enrolled": True,
            "samples_count": nova_qtd,
            "passphrase": passphrase.strip() or "Onix ativar sistema",
            "updated_at": agora,
        }

    def obter_perfil(self, username: str) -> dict[str, Any]:
        uname = username.strip().lower()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT passphrase, samples_count, updated_at FROM voice_profiles WHERE username = ?",
                (uname,),
            ).fetchone()
        if not row:
            return {"username": uname, "enrolled": False, "samples_count": 0, "passphrase": "Onix ativar sistema", "updated_at": None}
        return {
            "username": uname,
            "enrolled": True,
            "samples_count": int(row[1]),
            "passphrase": str(row[0]),
            "updated_at": str(row[2]),
        }

    def remover_voz(self, username: str) -> bool:
        uname = username.strip().lower()
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM voice_profiles WHERE username = ?", (uname,))
            conn.commit()
            return (cur.rowcount or 0) > 0

    def verificar_voz(
        self,
        username: str,
        features: Sequence[float],
        threshold: float = DEFAULT_THRESHOLD,
    ) -> dict[str, Any]:
        """Verifica (1:1) se a amostra vocal pertence ao usuário informado."""
        uname = username.strip().lower()
        amostra = _normalizar_vetor(features)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT embedding_json FROM voice_profiles WHERE username = ?",
                (uname,),
            ).fetchone()
            if not row:
                return {"matched": False, "username": uname, "similarity": 0.0, "reason": "Voz ainda não cadastrada para este usuário."}
            perfil = json.loads(row[0])
            sim = round(similaridade_cosseno(perfil, amostra), 4)
            ok = sim >= threshold
            conn.execute(
                "INSERT INTO voice_logs (username, matched, similarity, created_at) VALUES (?, ?, ?, ?)",
                (uname, 1 if ok else 0, sim, dt.datetime.now().isoformat(timespec="seconds")),
            )
            conn.commit()
        return {
            "matched": ok,
            "username": uname,
            "similarity": sim,
            "similarity_pct": round(sim * 100, 1),
            "threshold": threshold,
            "message": f"Voz confirmada para {uname} ({round(sim * 100, 1)}%)." if ok else f"Voz não corresponde ao perfil de {uname} ({round(sim * 100, 1)}%).",
        }

    def identificar_falante(
        self,
        features: Sequence[float],
        threshold: float = DEFAULT_THRESHOLD,
    ) -> dict[str, Any]:
        """Identifica (1:N) qual usuário cadastrado corresponde à amostra vocal."""
        amostra = _normalizar_vetor(features)
        with self._conn() as conn:
            rows = conn.execute("SELECT username, embedding_json FROM voice_profiles").fetchall()
        melhor_user: Optional[str] = None
        melhor_sim = -1.0
        for uname, emb_json in rows:
            sim = similaridade_cosseno(json.loads(emb_json), amostra)
            if sim > melhor_sim:
                melhor_sim = sim
                melhor_user = str(uname)
        reconhecido = melhor_user is not None and melhor_sim >= threshold
        return {
            "matched": reconhecido,
            "speaker": melhor_user if reconhecido else None,
            "similarity": round(max(0.0, melhor_sim), 4),
            "similarity_pct": round(max(0.0, melhor_sim) * 100, 1),
            "threshold": threshold,
        }

    def listar_perfis(self) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT username, passphrase, samples_count, updated_at FROM voice_profiles ORDER BY username"
            ).fetchall()
        return [
            {"username": r[0], "passphrase": r[1], "samples_count": int(r[2]), "updated_at": r[3]}
            for r in rows
        ]


def self_test() -> bool:
    """Valida cadastro biométrico de voz, refinamento incremental, verificação 1:1 e identificação 1:N."""
    with tempfile.TemporaryDirectory() as tmp:
        vb = VoiceBiometrics(Path(tmp) / "voice.db")
        voz_orlok = [0.9, 0.8, 0.7, 0.6, 0.2, 0.1, 0.1, 0.05] * 4
        voz_orlok_2 = [0.88, 0.82, 0.68, 0.58, 0.22, 0.11, 0.09, 0.06] * 4
        voz_ana = [0.05, 0.1, 0.15, 0.2, 0.85, 0.9, 0.8, 0.75] * 4

        p1 = vb.cadastrar_voz("orlokfalcom", voz_orlok, passphrase="Onix modo Jarvis")
        assert p1["enrolled"] is True and p1["samples_count"] == 1
        p2 = vb.cadastrar_voz("orlokfalcom", voz_orlok_2, passphrase="Onix modo Jarvis")
        assert p2["samples_count"] == 2
        vb.cadastrar_voz("ana", voz_ana)

        ver_ok = vb.verificar_voz("orlokfalcom", voz_orlok_2)
        assert ver_ok["matched"] is True and ver_ok["similarity"] > 0.95

        ver_fail = vb.verificar_voz("orlokfalcom", voz_ana)
        assert ver_fail["matched"] is False

        id_res = vb.identificar_falante(voz_ana)
        assert id_res["matched"] is True and id_res["speaker"] == "ana"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconhecimento e cadastro biométrico de voz da ONIX.")
    parser.add_argument("action", choices=["list", "test"])
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("voice_biometrics self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(VoiceBiometrics().listar_perfis(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
