#!/usr/bin/env python3
"""
ONIX Skill — Autenticação, Papéis (RBAC) e Limitações de Usuários (auth_rbac.py)

Implementa controle de acesso real no backend (OWASP A01 / A07) em Python 3.10+
stdlib + SQLite (`./memory/users_rbac.db`):
- Senhas protegidas com PBKDF2-HMAC-SHA256 (salt aleatório + 120.000 iterações)
  e comparação em tempo constante (`hmac.compare_digest`);
- Perfis:
  * `admin`: acesso total (chat, painel administrativo, gestão de usuários,
    auto-treino, fábrica de modelos, escudo cibernético, radar e rede Mesh);
  * `user`: interface humana limpa (apenas chat + consultas), sujeito a cota
    diária de tokens configurável pelo administrador e bloqueio de rotas admin.

Uso CLI:
  python3 skills/auth_rbac.py list
  python3 skills/auth_rbac.py test
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_AUTH_DB = BASE_DIR / "memory" / "users_rbac.db"
SESSION_TTL_SECONDS = 7 * 24 * 3600
PBKDF2_ITERS = 120_000
MAX_LOGIN_FAILURES = 5
LOGIN_LOCKOUT_SECONDS = 300.0
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _hash_senha(senha: str, salt_hex: Optional[str] = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, PBKDF2_ITERS)
    return salt.hex(), dk.hex()


_WEAK_PASSWORDS = {
    "1234", "12345", "123456", "12345678", "password", "senha", "senha123",
    "admin", "admin123", "qwerty", "onix123", "000000", "letmein",
}


def _validar_forca_senha(senha: str, exigir_complexa: bool = False) -> None:
    if len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    if senha.strip().lower() in _WEAK_PASSWORDS:
        raise ValueError("Senha muito comum/fraca. Escolha uma senha mais forte.")
    if exigir_complexa and (len(senha) < 8 or not any(c.isdigit() for c in senha)):
        raise ValueError("Senha administrativa exige no mínimo 8 caracteres com letras e números.")


def _obter_ou_gerar_senha_bootstrap(db_path: Path, env_var: str, label: str) -> str:
    """Obtém senha de variável de ambiente ou gera senha CSPRNG aleatória sem credenciais hardcoded (CWE-798)."""
    val = os.environ.get(env_var, "").strip()
    if val:
        return val
    gerada = secrets.token_urlsafe(18)
    secret_file = db_path.parent / ".onix_bootstrap_credentials.txt"
    try:
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        with secret_file.open("a", encoding="utf-8") as fh:
            fh.write(f"{dt.datetime.now().isoformat(timespec='seconds')} | {label}={gerada}\n")
        if os.name != "nt":
            os.chmod(secret_file, 0o600)
    except OSError:
        pass
    return gerada


def _hoje() -> str:
    return dt.date.today().isoformat()


class AuthRBAC:
    """Gerenciador de usuários, sessões, permissões e cotas diárias de tokens."""

    def __init__(self, db_path: Path = DEFAULT_AUTH_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._sessoes: dict[str, dict[str, Any]] = {}
        self._falhas_login: dict[str, list[float]] = {}
        self._init_db()
        self._garantir_contas_padrao()

    def _conn(self) -> contextlib.AbstractContextManager[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        try:
            conn.execute("PRAGMA busy_timeout = 15000")
            conn.execute("PRAGMA journal_mode = WAL")
        except sqlite3.OperationalError:
            pass
        return contextlib.closing(conn)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    email TEXT UNIQUE,
                    role TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    pwd_hash TEXT NOT NULL,
                    daily_token_limit INTEGER NOT NULL,
                    tokens_used_today INTEGER NOT NULL DEFAULT 0,
                    usage_date TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    role TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions (username)")
            # Migração automática não-destrutiva para bancos criados antes da coluna email
            cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "email" not in cols:
                conn.execute("ALTER TABLE users ADD COLUMN email TEXT")
            conn.execute("DELETE FROM sessions WHERE expires_at < ?", (time.time(),))
            conn.commit()

    def _garantir_contas_padrao(self) -> None:
        admin_user = os.environ.get("ONIX_ADMIN_USER", "orlokfalcom").strip().lower()

        with self._conn() as conn:
            existe_admin = conn.execute("SELECT 1 FROM users WHERE username = ?", (admin_user,)).fetchone()
            # Remove antiga conta genérica 'admin' se não for o administrador configurado
            if admin_user != "admin":
                conn.execute("DELETE FROM users WHERE username = 'admin'")
            cnt = int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
            conn.commit()

        if not existe_admin:
            admin_pwd = _obter_ou_gerar_senha_bootstrap(self.db_path, "ONIX_ADMIN_PASSWORD", f"admin:{admin_user}")
            self.criar_usuario(admin_user, admin_pwd, role="admin", daily_token_limit=100000)
        if cnt == 0:
            user_pwd = _obter_ou_gerar_senha_bootstrap(self.db_path, "ONIX_USER_PASSWORD", "user:usuario")
            self.criar_usuario("usuario", user_pwd, role="user", daily_token_limit=2000)

    def criar_usuario(
        self,
        username: str,
        password: str,
        role: str = "user",
        daily_token_limit: int = 2000,
        email: Optional[str] = None,
    ) -> dict[str, Any]:
        """Cria um novo usuário (`admin` ou `user`) com e-mail exclusivo opcional e cota diária."""
        uname = username.strip().lower()
        if not uname or len(uname) < 3 or not all(c.isalnum() or c in "._-@" for c in uname):
            raise ValueError("Nome de usuário inválido (mín. 3 caracteres alfanuméricos).")
        _validar_forca_senha(password, exigir_complexa=(role == "admin"))
        if role not in {"admin", "user"}:
            raise ValueError("Papel deve ser 'admin' ou 'user'.")

        clean_email: Optional[str] = None
        if email is not None and email.strip():
            clean_email = email.strip().lower()
            if not EMAIL_RE.match(clean_email):
                raise ValueError("Formato de e-mail inválido.")

        salt, pwd_hash = _hash_senha(password)
        agora = dt.datetime.now().isoformat(timespec="seconds")
        limite = max(100, daily_token_limit)
        try:
            with self._conn() as conn:
                conn.execute(
                    """
                    INSERT INTO users (username, email, role, salt, pwd_hash, daily_token_limit, tokens_used_today, usage_date, active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 0, ?, 1, ?)
                    """,
                    (uname, clean_email, role, salt, pwd_hash, limite, _hoje(), agora),
                )
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError("Este e-mail ou nome de usuário já está cadastrado.") from exc
        return {
            "username": uname,
            "email": clean_email,
            "role": role,
            "daily_token_limit": limite,
            "active": True,
        }

    def registrar_por_email(
        self,
        email: str,
        password: str,
        daily_token_limit: int = 2000,
    ) -> dict[str, Any]:
        """Autocadastro de usuário exclusivo por e-mail (sempre com papel 'user', nunca 'admin')."""
        clean_email = email.strip().lower()
        if not EMAIL_RE.match(clean_email):
            raise ValueError("Informe um endereço de e-mail válido.")
        if len(password) < 4:
            raise ValueError("A senha deve ter pelo menos 4 caracteres.")

        with self._conn() as conn:
            existente = conn.execute(
                "SELECT 1 FROM users WHERE lower(email) = ? OR username = ?",
                (clean_email, clean_email),
            ).fetchone()
            if existente:
                raise ValueError("Este e-mail já possui uma conta cadastrada na ONIX.")

            local_part = re.sub(r"[^a-z0-9._-]", "", clean_email.split("@", 1)[0])
            base_uname = local_part if len(local_part) >= 3 else f"usr_{local_part or 'onix'}"
            uname = base_uname
            while conn.execute("SELECT 1 FROM users WHERE username = ?", (uname,)).fetchone():
                uname = f"{base_uname}_{secrets.token_hex(2)}"

        self.criar_usuario(
            username=uname,
            password=password,
            role="user",
            daily_token_limit=daily_token_limit,
            email=clean_email,
        )
        sessao = self.autenticar(clean_email, password)
        if sessao is None:
            raise RuntimeError("Falha ao iniciar sessão após o cadastro.")
        return sessao

    def _persistir_sessao(self, token: str, username: str, role: str) -> None:
        exp = time.time() + SESSION_TTL_SECONDS
        self._sessoes[token] = {"username": username, "role": role, "expires_at": exp}
        agora = dt.datetime.now().isoformat(timespec="seconds")
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sessions (token_hash, username, role, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
                (_hash_token(token), username, role, exp, agora),
            )
            conn.commit()

    def _esta_bloqueado_bruteforce(self, ident: str) -> bool:
        agora = time.time()
        tentativas = [t for t in self._falhas_login.get(ident, []) if (agora - t) < LOGIN_LOCKOUT_SECONDS]
        self._falhas_login[ident] = tentativas
        return len(tentativas) >= MAX_LOGIN_FAILURES

    def autenticar(self, username: str, password: str) -> Optional[dict[str, Any]]:
        """Autentica usuário por username ou e-mail e retorna token de sessão persistente + perfil."""
        ident = username.strip().lower()
        if not ident or self._esta_bloqueado_bruteforce(ident):
            return None
        with self._conn() as conn:
            row = conn.execute(
                "SELECT username, email, role, salt, pwd_hash, daily_token_limit, tokens_used_today, usage_date, active "
                "FROM users WHERE username = ? OR lower(email) = ?",
                (ident, ident),
            ).fetchone()
        if not row or not int(row[8]):
            self._falhas_login.setdefault(ident, []).append(time.time())
            return None
        _, calc_hash = _hash_senha(password, salt_hex=row[3])
        if not hmac.compare_digest(calc_hash, row[4]):
            self._falhas_login.setdefault(ident, []).append(time.time())
            return None

        self._falhas_login.pop(ident, None)
        token = secrets.token_urlsafe(32)
        usados = int(row[6]) if row[7] == _hoje() else 0
        self._persistir_sessao(token, row[0], row[2])
        return {
            "token": token,
            "username": row[0],
            "email": row[1],
            "role": row[2],
            "daily_token_limit": int(row[5]),
            "tokens_used_today": usados,
        }

    def criar_sessao_biometrica(self, username: str) -> Optional[dict[str, Any]]:
        """Cria sessão autenticada persistente para usuário verificado por biometria vocal."""
        ident = username.strip().lower()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT username, email, role, daily_token_limit, tokens_used_today, usage_date, active "
                "FROM users WHERE username = ?",
                (ident,),
            ).fetchone()
        if not row or not int(row[6]):
            return None
        token = secrets.token_urlsafe(32)
        usados = int(row[4]) if row[5] == _hoje() else 0
        self._persistir_sessao(token, row[0], row[2])
        return {
            "token": token,
            "username": row[0],
            "email": row[1],
            "role": row[2],
            "daily_token_limit": int(row[3]),
            "tokens_used_today": usados,
            "auth_method": "voice_biometrics",
        }

    def revogar_token(self, token: str) -> bool:
        """Encerra sessão no servidor (logout real) removendo o token da memória e do SQLite."""
        if not token:
            return False
        self._sessoes.pop(token, None)
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))
            conn.commit()
            return (cur.rowcount or 0) > 0

    def alterar_senha(self, username: str, senha_atual: str, nova_senha: str) -> bool:
        """Permite ao próprio usuário alterar sua senha validando a senha atual."""
        uname = username.strip().lower()
        if len(nova_senha) < 6:
            raise ValueError("A nova senha deve ter pelo menos 6 caracteres.")
        with self._conn() as conn:
            row = conn.execute(
                "SELECT salt, pwd_hash FROM users WHERE username = ? AND active = 1",
                (uname,),
            ).fetchone()
            if not row:
                raise ValueError("Usuário não encontrado ou inativo.")
            _, calc_hash = _hash_senha(senha_atual, salt_hex=row[0])
            if not hmac.compare_digest(calc_hash, row[1]):
                raise ValueError("Senha atual incorreta.")
            novo_salt, novo_hash = _hash_senha(nova_senha)
            conn.execute(
                "UPDATE users SET salt = ?, pwd_hash = ? WHERE username = ?",
                (novo_salt, novo_hash, uname),
            )
            conn.commit()
        return True

    def validar_token(self, token: str) -> Optional[dict[str, Any]]:
        """Valida token Bearer (memória ou SQLite persistente) e retorna dados atualizados do usuário."""
        if not token:
            return None
        sess = self._sessoes.get(token)
        if not sess:
            th = _hash_token(token)
            with self._conn() as conn:
                srow = conn.execute(
                    "SELECT username, role, expires_at FROM sessions WHERE token_hash = ?",
                    (th,),
                ).fetchone()
            if not srow:
                return None
            sess = {"username": srow[0], "role": srow[1], "expires_at": float(srow[2])}
            self._sessoes[token] = sess

        if time.time() > float(sess["expires_at"]):
            self.revogar_token(token)
            return None

        with self._conn() as conn:
            row = conn.execute(
                "SELECT username, email, role, daily_token_limit, tokens_used_today, usage_date, active "
                "FROM users WHERE username = ?",
                (sess["username"],),
            ).fetchone()
        if not row or not int(row[6]):
            self.revogar_token(token)
            return None
        usados = int(row[4]) if row[5] == _hoje() else 0
        return {
            "username": row[0],
            "email": row[1],
            "role": row[2],
            "daily_token_limit": int(row[3]),
            "tokens_used_today": usados,
            "remaining_tokens": max(0, int(row[3]) - usados),
        }

    def verificar_e_consumir_cota(self, username: str, tokens_gastos: int = 0) -> tuple[bool, dict[str, int]]:
        """Verifica se o usuário ainda tem cota diária e registra consumo."""
        hoje = _hoje()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT daily_token_limit, tokens_used_today, usage_date FROM users WHERE username = ?",
                (username,),
            ).fetchone()
            if not row:
                return False, {"limit": 0, "used": 0, "remaining": 0}
            limite = int(row[0])
            usados = int(row[1]) if row[2] == hoje else 0
            if tokens_gastos == 0:
                return usados < limite, {"limit": limite, "used": usados, "remaining": max(0, limite - usados)}
            novo_usado = usados + max(0, tokens_gastos)
            conn.execute(
                "UPDATE users SET tokens_used_today = ?, usage_date = ? WHERE username = ?",
                (novo_usado, hoje, username),
            )
            conn.commit()
            return novo_usado <= limite, {"limit": limite, "used": novo_usado, "remaining": max(0, limite - novo_usado)}

    def listar_usuarios(self) -> list[dict[str, Any]]:
        hoje = _hoje()
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT username, email, role, daily_token_limit, tokens_used_today, usage_date, active, created_at "
                "FROM users ORDER BY role, username"
            ).fetchall()
        return [
            {
                "username": r[0],
                "email": r[1],
                "role": r[2],
                "daily_token_limit": int(r[3]),
                "tokens_used_today": int(r[4]) if r[5] == hoje else 0,
                "active": bool(r[6]),
                "created_at": r[7],
            }
            for r in rows
        ]

    def atualizar_usuario(
        self,
        username: str,
        active: Optional[bool] = None,
        daily_token_limit: Optional[int] = None,
    ) -> bool:
        """Permite ao administrador bloquear/desbloquear usuário ou ajustar cota diária."""
        uname = username.strip().lower()
        admin_principal = os.environ.get("ONIX_ADMIN_USER", "orlokfalcom").strip().lower()
        if uname in {admin_principal, "orlokfalcom"} and active is False:
            raise ValueError(f"Não é permitido desativar a conta principal '{uname}'.")
        with self._conn() as conn:
            if active is not None:
                conn.execute("UPDATE users SET active = ? WHERE username = ?", (1 if active else 0, uname))
            if daily_token_limit is not None:
                conn.execute("UPDATE users SET daily_token_limit = ? WHERE username = ?", (max(100, daily_token_limit), uname))
            conn.commit()
            return conn.total_changes > 0


def self_test() -> bool:
    """Valida criação de usuários, cadastro exclusivo por e-mail, login PBKDF2, RBAC, anti-senha-fraca e cota diária."""
    old_adm_u = os.environ.get("ONIX_ADMIN_USER")
    old_adm_p = os.environ.get("ONIX_ADMIN_PASSWORD")
    old_usr_p = os.environ.get("ONIX_USER_PASSWORD")
    test_adm_pwd = "TestAdm#" + secrets.token_hex(4)
    test_usr_pwd = "TestUsr#" + secrets.token_hex(4)
    os.environ["ONIX_ADMIN_USER"] = "orlokfalcom"
    os.environ["ONIX_ADMIN_PASSWORD"] = test_adm_pwd
    os.environ["ONIX_USER_PASSWORD"] = test_usr_pwd
    try:
        with tempfile.TemporaryDirectory() as tmp:
            auth = AuthRBAC(Path(tmp) / "auth.db")
            adm = auth.autenticar("orlokfalcom", test_adm_pwd)
            assert adm is not None and adm["role"] == "admin"
            assert auth.autenticar("admin", "onix123") is None

            usr = auth.autenticar("usuario", test_usr_pwd)
            assert usr is not None and usr["role"] == "user"
            assert auth.autenticar("usuario", "senha_errada") is None

            # Senha fraca deve ser bloqueada
            try:
                auth.registrar_por_email("fraco@exemplo.com", "123456")
                raise AssertionError("Deveria rejeitar senha fraca")
            except ValueError:
                pass

            # Autocadastro por e-mail exclusivo (sempre role='user')
            reg = auth.registrar_por_email("ana@exemplo.com", "Segredo#2026")
            assert reg["role"] == "user" and reg["email"] == "ana@exemplo.com" and reg["token"]
            login_email = auth.autenticar("ana@exemplo.com", "Segredo#2026")
            assert login_email is not None and login_email["username"] == reg["username"]

            # E-mail duplicado deve ser rejeitado
            try:
                auth.registrar_por_email("ANA@exemplo.com", "OutraSenha#99")
                raise AssertionError("Deveria rejeitar e-mail duplicado")
            except ValueError:
                pass

            ok_pre, _ = auth.verificar_e_consumir_cota("usuario", 0)
            assert ok_pre is True
            auth.verificar_e_consumir_cota("usuario", 2000)
            ok_pos, info = auth.verificar_e_consumir_cota("usuario", 0)
            assert ok_pos is False and info["remaining"] == 0

            auth.atualizar_usuario("usuario", active=False)
            assert auth.autenticar("usuario", test_usr_pwd) is None

            # Persistência de sessão após reinício (nova instância AuthRBAC) e logout real
            auth2 = AuthRBAC(Path(tmp) / "auth.db")
            val = auth2.validar_token(adm["token"])
            assert val is not None and val["username"] == "orlokfalcom"
            assert auth2.revogar_token(adm["token"]) is True
            assert auth2.validar_token(adm["token"]) is None

            # Alteração de senha
            assert auth2.alterar_senha("orlokfalcom", test_adm_pwd, "NovaSenha#2026") is True
            assert auth2.autenticar("orlokfalcom", "NovaSenha#2026") is not None
        return True
    finally:
        for k, prev in (("ONIX_ADMIN_USER", old_adm_u), ("ONIX_ADMIN_PASSWORD", old_adm_p), ("ONIX_USER_PASSWORD", old_usr_p)):
            if prev is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = prev


def main() -> int:
    parser = argparse.ArgumentParser(description="Sistema RBAC e cotas de usuários da ONIX.")
    parser.add_argument("action", choices=["list", "test"])
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("auth_rbac self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(AuthRBAC().listar_usuarios(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
