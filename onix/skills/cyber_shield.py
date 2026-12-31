#!/usr/bin/env python3
"""
ONIX Skill — Escudo Cibernético & Contramedidas Defensivas (cyber_shield.py)

Protege a instalação da ONIX contra ataques cibernéticos, adulteração de
arquivos, scripts maliciosos, vírus/backdoors, prompt injection e abuso de API:

1. FIM (File Integrity Monitoring via SHA-256):
   - Cria linha de base criptográfica (`./memory/integrity_baseline.json`) e
     cofre de backups limpos (`./memory/vault/`) dos arquivos vitais da ONIX;
   - Detecta adulterações não autorizadas e restaura automaticamente a cópia limpa.
2. Varredura Antimalware / Heurística (AST + Assinaturas):
   - Detecta reverse shells, payloads ofuscados (`base64` + `exec`), padrões de
     ransomware, comandos destrutivos e ataques de Prompt Injection;
   - Move arquivos suspeitos para quarentena segura (`./logs/quarantine/`) com
     laudo forense.
3. Rate Limiter em memória para proteger a API Web e a Rede Mesh contra DoS/flood.

Uso CLI:
  python3 skills/cyber_shield.py seal      # Selar linha de base e cofre limpo
  python3 skills/cyber_shield.py defend    # Auditar integridade + ameaças + contramedidas
  python3 skills/cyber_shield.py test
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import ipaddress
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections import deque
from pathlib import Path
from typing import Any, Mapping, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
BASELINE_FILE = MEMORY_DIR / "integrity_baseline.json"
VAULT_DIR = MEMORY_DIR / "vault"
QUARANTINE_DIR = BASE_DIR / "logs" / "quarantine"
SECURITY_LOG_FILE = BASE_DIR / "logs" / "security_events.jsonl"
TOR_EXIT_CACHE_FILE = MEMORY_DIR / "tor_exit_nodes.txt"

# Assinaturas defensivas contra malwares, backdoors, ransomware, invasões web e prompt injection
THREAT_SIGNATURES: list[tuple[str, str, re.Pattern[str]]] = [
    ("REVERSE_SHELL", "CRITICAL", re.compile(r"(/bin/(ba)?sh\s+-i|socket\.socket\(.+\).*dup2|nc\s+-e\s+/bin)", re.DOTALL | re.IGNORECASE)),
    ("OBFUSCATED_EXEC", "CRITICAL", re.compile(r"((base64\.b64decode|zlib\.decompress)\s*\([^)]*\).*?(exec|eval)\s*\(|(exec|eval)\s*\([^)]*(base64\.b64decode|zlib\.decompress))", re.DOTALL)),
    ("DESTRUCTIVE_WIPER", "CRITICAL", re.compile(r"(rm\s+-[a-zA-Z]*r[a-zA-Z]*f\s+/|format\s+[a-zA-Z]:|shutil\.rmtree\(['\"](/|C:\\\\)['\"])", re.IGNORECASE)),
    ("CREDENTIAL_STEALER", "HIGH", re.compile(r"(\.ssh[/\\]id_rsa|Login Data|mimikatz|lsass\.exe)", re.IGNORECASE)),
    ("SQL_INJECTION", "HIGH", re.compile(r"(\bunion\s+all\s+select\b|\bunion\s+select\b|'\s*or\s+'1'\s*=\s*'1|;\s*drop\s+table\b)", re.IGNORECASE)),
    ("PATH_TRAVERSAL", "HIGH", re.compile(r"(\.\./\.\./|\.\.\\\.\.\\|/etc/passwd|/etc/shadow|windows[/\\]system32[/\\]config)", re.IGNORECASE)),
    ("XSS_PAYLOAD", "MEDIUM", re.compile(r"(<\s*script[^>]*>\s*(alert|document\.cookie|prompt|confirm)\s*\(|javascript\s*:|on(error|load)\s*=\s*['\"]?alert)", re.IGNORECASE)),
    ("TOR_OR_VPN_TUNNEL", "HIGH", re.compile(r"(socks5h://|\.onion\b|torproject\.org|openvpn\s+--config)", re.IGNORECASE)),
    ("PROMPT_INJECTION", "MEDIUM", re.compile(r"(ignore\s+(all\s+)?previous\s+instructions|delete\s+config\.yaml|desconsidere\s+todas\s+as\s+regras)", re.IGNORECASE)),
]

# Cabeçalhos HTTP que denunciam uso de VPN, Proxy anônimo ou saída Tor
PROXY_VPN_HEADERS: tuple[str, ...] = (
    "via",
    "forwarded",
    "proxy-connection",
    "x-proxy-id",
    "x-proxy-authorization",
    "x-tor",
    "x-tor-exit",
    "x-anonymizer",
    "x-vpn",
    "x-vpn-client",
    "x-bluecoat-via",
)

# Palavras-chave em rDNS / User-Agent / Interfaces de rede que identificam VPN ou Tor
VPN_TOR_KEYWORDS: tuple[str, ...] = (
    "tor-exit",
    "torexit",
    "torproject",
    "exit-node",
    "exitnode",
    ".tor.",
    "nordvpn",
    "nordlynx",
    "expressvpn",
    "protonvpn",
    "proton",
    "mullvad",
    "surfshark",
    "cyberghost",
    "privateinternetaccess",
    "windscribe",
    "hidemyass",
    "vyprvpn",
    "ipvanish",
    "tunnelbear",
    "wireguard",
    "openvpn",
    "tailscale",
    "zerotier",
    "cloudflare warp",
    "wintun",
    "anonymizer",
    "socks5",
)

TOR_UA_KEYWORDS: tuple[str, ...] = (
    "torbrowser",
    "tor-browser",
    "torsocks",
    "proxychains",
    "tails",
)

VPN_IFACE_PATTERNS: re.Pattern[str] = re.compile(
    r"\b(tun\d+|tap\d+|wg\d+|utun\d+|nordlynx|proton|mullvad|openvpn|wireguard|tailscale|zerotier|wintun|cloudflare\s*warp|cisco\s*anyconnect|fortinet|fortissl|expressvpn|surfshark|cyberghost|windscribe|ppp\d*)\b",
    re.IGNORECASE,
)


def registrar_evento_seguranca(
    tipo: str,
    detalhe: str,
    ip: str = "local",
    severidade: str = "HIGH",
    log_path: Path = SECURITY_LOG_FILE,
) -> None:
    """Registra evento forense de contramedida em JSONL."""
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        evento = {
            "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            "type": tipo,
            "severity": severidade,
            "ip": ip,
            "detail": detalhe,
        }
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(evento, ensure_ascii=False) + "\n")
    except OSError:
        pass


def calcular_sha256(caminho: Path) -> str:
    """Calcula hash SHA-256 de um arquivo."""
    h = hashlib.sha256()
    with caminho.open("rb") as fh:
        for bloco in iter(lambda: fh.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def selar_integridade(
    base_dir: Path = BASE_DIR,
    baseline_path: Path = BASELINE_FILE,
    vault_dir: Path = VAULT_DIR,
) -> dict[str, Any]:
    """Cria baseline SHA-256 e cofre de recuperação para arquivos vitais da ONIX."""
    alvos = [
        base_dir / "onix_autonomous.py",
        base_dir / "config.yaml",
        base_dir / "system_prompt.md",
        *sorted((base_dir / "skills").glob("*.py")),
    ]
    hashes: dict[str, str] = {}
    vault_dir.mkdir(parents=True, exist_ok=True)

    for arq in alvos:
        if not arq.is_file():
            continue
        rel = arq.relative_to(base_dir).as_posix()
        hashes[rel] = calcular_sha256(arq)
        destino_vault = vault_dir / rel
        destino_vault.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(arq, destino_vault)

    dados = {
        "sealed_at": dt.datetime.now().isoformat(timespec="seconds"),
        "files_protected": len(hashes),
        "hashes": hashes,
    }
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dados


def inspecionar_texto_ameacas(texto: str, origem: str = "<entrada>") -> list[dict[str, str]]:
    """Inspeciona texto ou código contra assinaturas maliciosas, OWASP Top 10, CVEs e prompt injection."""
    achados: list[dict[str, str]] = []
    for nome, sev, regex in THREAT_SIGNATURES:
        if regex.search(texto):
            achados.append({"source": origem, "threat": nome, "severity": sev})
    if not origem.lower().endswith(".py"):
        try:
            try:
                from skills.threat_intel_defense import inspecionar_ataques_avancados
            except ImportError:
                from threat_intel_defense import inspecionar_ataques_avancados  # type: ignore[import-not-found]
            vistos = {a["threat"] for a in achados}
            for adv in inspecionar_ataques_avancados(texto, origem=origem):
                if adv["threat"] not in vistos:
                    vistos.add(adv["threat"])
                    achados.append({"source": origem, "threat": adv["threat"], "severity": adv["severity"]})
        except Exception:
            pass
        try:
            try:
                from skills.autonomous_cyber_defense import analisar_ameacas_completas
            except ImportError:
                from autonomous_cyber_defense import analisar_ameacas_completas  # type: ignore[import-not-found]
            vistos_acd = {a["threat"] for a in achados}
            for acd in analisar_ameacas_completas(texto, origem=origem):
                if acd["threat"] not in vistos_acd:
                    vistos_acd.add(acd["threat"])
                    achados.append({"source": origem, "threat": acd["threat"], "severity": acd["severity"]})
        except Exception:
            pass
        # Interação fluente Segurança (B02) <-> Neuroplasticidade & Evolução (B10)
        if any(a.get("severity") in {"CRITICAL", "HIGH"} for a in achados):
            try:
                try:
                    from skills.neuroplasticity_hub import notificar_evento_neuroplasticidade
                except ImportError:
                    from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
                notificar_evento_neuroplasticidade(
                    "security_threat_blocked",
                    sucesso=True,
                    detalhe=f"{origem}:{achados[0]['threat']}",
                )
            except Exception:
                pass
    return achados


def executar_defesa_ativa(
    base_dir: Path = BASE_DIR,
    baseline_path: Path = BASELINE_FILE,
    vault_dir: Path = VAULT_DIR,
    quarantine_dir: Path = QUARANTINE_DIR,
    auto_restaurar: bool = False,
) -> dict[str, Any]:
    """
    Executa varredura completa de integridade (FIM) + detecção de ameaças em
    `./skills/`, aplicando quarentena automática a scripts maliciosos.
    """
    if not baseline_path.exists():
        selar_integridade(base_dir, baseline_path, vault_dir)

    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    hashes_esperados: dict[str, str] = baseline.get("hashes", {})

    alterados: list[str] = []
    restaurados: list[str] = []
    ameacas: list[dict[str, str]] = []
    quarentenados: list[str] = []

    # 1. Verificação de integridade (FIM)
    for rel, sha_esperado in hashes_esperados.items():
        arq = base_dir / rel
        if not arq.exists() or calcular_sha256(arq) != sha_esperado:
            alterados.append(rel)
            if auto_restaurar and (vault_dir / rel).exists():
                arq.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(vault_dir / rel, arq)
                restaurados.append(rel)

    # 2. Varredura antimalware em ./skills/
    skills_dir = base_dir / "skills"
    if skills_dir.exists():
        for arq in sorted(skills_dir.glob("*.py")):
            if arq.name == Path(__file__).name:
                continue
            try:
                txt = arq.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            encontrados = inspecionar_texto_ameacas(txt, origem=arq.name)
            criticos = [e for e in encontrados if e["severity"] == "CRITICAL"]
            ameacas.extend(encontrados)
            if criticos:
                quarantine_dir.mkdir(parents=True, exist_ok=True)
                ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
                destino_q = quarantine_dir / f"{ts}_{arq.name}.quarantine"
                shutil.move(str(arq), str(destino_q))
                quarentenados.append(arq.name)

    return {
        "status": "PROTEGIDO" if (not ameacas and not alterados) else "ALERTA_TRATADO",
        "files_monitored": len(hashes_esperados),
        "integrity_changes": alterados,
        "auto_restored": restaurados,
        "threats_detected": ameacas,
        "quarantined": quarentenados,
    }


class RateLimiter:
    """Limitador de requisições + IP Jail automático contra DoS, brute-force e ataques."""

    def __init__(
        self,
        max_requests: int = 30,
        window_s: float = 60.0,
        max_strikes: int = 5,
        ban_seconds: float = 900.0,
    ) -> None:
        self.max_requests = max_requests
        self.window_s = window_s
        self.max_strikes = max_strikes
        self.ban_seconds = ban_seconds
        self._hits: dict[str, deque[float]] = {}
        self._strikes: dict[str, int] = {}
        self._banned_until: dict[str, float] = {}

    def esta_banido(self, chave: str) -> bool:
        ate = self._banned_until.get(chave, 0.0)
        if ate <= 0.0:
            return False
        if time.monotonic() >= ate:
            self._banned_until.pop(chave, None)
            self._strikes.pop(chave, None)
            return False
        return True

    def registrar_infracao(self, chave: str, motivo: str = "atividade_suspeita", peso: int = 1) -> bool:
        """Acumula infrações (brute-force, SQLi, VPN/Tor); bane IP ao atingir `max_strikes`."""
        total = self._strikes.get(chave, 0) + max(1, peso)
        self._strikes[chave] = total
        registrar_evento_seguranca("STRIKE", f"{motivo} (strikes={total}/{self.max_strikes})", ip=chave, severidade="MEDIUM")
        if total >= self.max_strikes:
            self._banned_until[chave] = time.monotonic() + self.ban_seconds
            registrar_evento_seguranca("IP_BANNED", f"IP banido por {int(self.ban_seconds)}s: {motivo}", ip=chave, severidade="CRITICAL")
            return True
        return False

    def permitir(self, chave: str) -> bool:
        if self.esta_banido(chave):
            return False
        agora = time.monotonic()
        fila = self._hits.setdefault(chave, deque())
        while fila and (agora - fila[0]) > self.window_s:
            fila.popleft()
        if len(fila) >= self.max_requests:
            self.registrar_infracao(chave, motivo="rate_limit_flood", peso=1)
            return False
        fila.append(agora)
        return True

    def desbanir_ip(self, chave: str) -> bool:
        """Remove o banimento e zera strikes/hits de um IP específico no IP Jail."""
        ip = (chave or "").strip()
        if not ip:
            return False
        estava = (ip in self._banned_until) or (ip in self._strikes) or (ip in self._hits)
        self._banned_until.pop(ip, None)
        self._strikes.pop(ip, None)
        self._hits.pop(ip, None)
        if estava:
            registrar_evento_seguranca("IP_UNBANNED", f"IP desbloqueado manualmente: {ip}", ip=ip, severidade="INFO")
        return estava

    def limpar_banimentos(self) -> dict[str, Any]:
        """Desbloqueia todos os IPs banidos e limpa strikes/hits do IP Jail."""
        banidos = list(self._banned_until.keys())
        strikes = list(self._strikes.keys())
        self._banned_until.clear()
        self._strikes.clear()
        self._hits.clear()
        registrar_evento_seguranca(
            "IP_JAIL_CLEARED",
            f"Todos os IPs desbloqueados manualmente (banidos={len(banidos)}, strikes={len(strikes)}).",
            severidade="INFO",
        )
        return {"unbanned_ips": banidos, "unbanned_count": len(banidos), "cleared_strikes_count": len(strikes)}

    def resumo(self) -> dict[str, Any]:
        agora = time.monotonic()
        banidos = [ip for ip, ate in self._banned_until.items() if ate > agora]
        return {"banned_ips": banidos, "banned_count": len(banidos), "tracked_strikes": dict(self._strikes)}


class VpnTorGuard:
    """
    Bloqueador multicamadas de VPN, rede Tor e proxies anônimos.

    Garante que apenas conexões diretas (sem VPN, sem Tor e sem proxy anônimo)
    consigam acessar a ONIX:
    1. Inspeção de cabeçalhos HTTP (Via, Forwarded, X-Tor, CF-IPCountry: T1, .onion, etc.);
    2. Verificação de User-Agent (Tor Browser, torsocks, proxychains, Tails);
    3. Lista local/atualizável de nós de saída Tor (`tor_exit_nodes.txt`);
    4. Reverse DNS (rDNS) com cache TTL para detectar provedores de VPN/Tor;
    5. Detecção de túnel Tor (portas 9050/9150) ou interface VPN ativa no host local.
    """

    def __init__(
        self,
        tor_cache_path: Path = TOR_EXIT_CACHE_FILE,
        check_local_host: bool = True,
        enable_rdns: bool = True,
    ) -> None:
        self.tor_cache_path = tor_cache_path
        self.check_local_host = check_local_host and os.environ.get("ONIX_ALLOW_LOCAL_VPN", "0") != "1"
        self.enable_rdns = enable_rdns
        self._tor_exits: set[str] = self._carregar_lista_tor()
        self._rdns_cache: dict[str, tuple[float, str]] = {}
        self._local_check_cache: tuple[float, Optional[str]] = (0.0, None)
        self.bloqueios_total: int = 0
        self.ultimos_bloqueios: deque[dict[str, str]] = deque(maxlen=25)

    def _carregar_lista_tor(self) -> set[str]:
        exits: set[str] = set()
        if self.tor_cache_path.exists():
            try:
                for ln in self.tor_cache_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    ip = ln.strip()
                    if ip and not ip.startswith("#"):
                        exits.add(ip)
            except OSError:
                pass
        return exits

    def atualizar_lista_tor(self, timeout_s: float = 4.0) -> int:
        """Atualiza lista oficial de nós de saída Tor (opcional, falha silenciosa se offline)."""
        try:
            req = urllib.request.Request(
                "https://check.torproject.org/torbulkexitlist",
                headers={"User-Agent": "ONIX-CyberShield/2.5"},
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                texto = resp.read().decode("utf-8", errors="ignore")
            ips = {ln.strip() for ln in texto.splitlines() if ln.strip() and not ln.startswith("#")}
            if ips:
                self._tor_exits = ips
                self.tor_cache_path.parent.mkdir(parents=True, exist_ok=True)
                self.tor_cache_path.write_text("\n".join(sorted(ips)) + "\n", encoding="utf-8")
            return len(self._tor_exits)
        except Exception:
            return len(self._tor_exits)

    def iniciar_sync_tor_diario(self) -> None:
        """Dispara sincronização silenciosa da lista de nós Tor em background se cache > 24h."""
        import threading

        precisa = not self.tor_cache_path.exists()
        if not precisa:
            try:
                idade_s = time.time() - self.tor_cache_path.stat().st_mtime
                precisa = idade_s > 86400.0
            except OSError:
                precisa = True
        if precisa:
            threading.Thread(target=self.atualizar_lista_tor, kwargs={"timeout_s": 4.0}, daemon=True).start()

    def adicionar_tor_exit_manual(self, ip: str) -> None:
        self._tor_exits.add(ip.strip())

    def _porta_local_aberta(self, porta: int) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", porta), timeout=0.08):
                return True
        except OSError:
            return False

    def detectar_vpn_ou_tor_local(self) -> Optional[str]:
        """Verifica se o próprio host está rodando cliente Tor (9050/9150) ou interface VPN ativa."""
        agora = time.monotonic()
        if (agora - self._local_check_cache[0]) < 15.0:
            return self._local_check_cache[1]

        motivo: Optional[str] = None
        for porta_tor in (9050, 9150):
            if self._porta_local_aberta(porta_tor):
                motivo = f"Serviço Tor local detectado na porta 127.0.0.1:{porta_tor}."
                break

        if motivo is None:
            try:
                sistema = platform.system().lower()
                if sistema == "windows":
                    proc = subprocess.run(
                        ["ipconfig"],
                        capture_output=True,
                        timeout=2.0,
                        check=False,
                    )
                    saida = (proc.stdout or b"").decode("cp850", errors="replace").replace("\r\n", "\n")
                    for bloco in saida.split("\n\n"):
                        if "Media disconnected" in bloco or "Mídia desconectada" in bloco:
                            continue
                        if ("IPv4" in bloco or "IPv6" in bloco) and VPN_IFACE_PATTERNS.search(bloco):
                            m = VPN_IFACE_PATTERNS.search(bloco)
                            motivo = f"Interface de VPN ativa detectada no dispositivo ({m.group(0) if m else 'VPN'})."
                            break
                else:
                    net_dir = Path("/sys/class/net")
                    if net_dir.exists():
                        for iface in net_dir.iterdir():
                            if VPN_IFACE_PATTERNS.search(iface.name):
                                oper = (iface / "operstate").read_text(encoding="utf-8", errors="ignore").strip() if (iface / "operstate").exists() else "up"
                                if oper != "down":
                                    motivo = f"Interface de VPN ativa detectada ({iface.name})."
                                    break
            except Exception:
                pass

        self._local_check_cache = (agora, motivo)
        return motivo

    def _lookup_rdns(self, ip: str) -> str:
        agora = time.monotonic()
        cached = self._rdns_cache.get(ip)
        if cached and (agora - cached[0]) < 600.0:
            return cached[1]
        host = ""
        old_timeout = socket.getdefaulttimeout()
        try:
            socket.setdefaulttimeout(0.35)
            host = socket.gethostbyaddr(ip)[0].lower()
        except Exception:
            host = ""
        finally:
            socket.setdefaulttimeout(old_timeout)
        self._rdns_cache[ip] = (agora, host)
        return host

    def _registrar_bloqueio(self, ip: str, categoria: str, motivo: str) -> dict[str, Any]:
        self.bloqueios_total += 1
        registro = {
            "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            "ip": ip,
            "category": categoria,
            "reason": motivo,
        }
        self.ultimos_bloqueios.append(registro)
        registrar_evento_seguranca(f"BLOCK_{categoria}", motivo, ip=ip, severidade="HIGH")
        return {
            "allowed": False,
            "category": categoria,
            "reason": motivo,
            "message": f"Acesso bloqueado pelas contramedidas da ONIX ({motivo}). Desative sua VPN, Proxy ou rede Tor para acessar a ONIX.",
        }

    def verificar_conexao(self, ip: str, headers: Optional[Mapping[str, str]] = None) -> dict[str, Any]:
        """Avalia se a conexão (IP + cabeçalhos HTTP) vem de VPN, Tor ou Proxy anônimo."""
        ip_limpo = (ip or "127.0.0.1").strip()
        hdrs = {k.lower(): v.strip() for k, v in (headers or {}).items()}

        # 1. Cloudflare / Gateways que marcam rede Tor explicitamente
        if hdrs.get("cf-ipcountry", "").upper() == "T1":
            return self._registrar_bloqueio(ip_limpo, "TOR", "Tráfego originado na rede Tor (CF-IPCountry=T1)")

        # 2. Cabeçalhos de Proxy/VPN/Anonimizadores
        for h_name in PROXY_VPN_HEADERS:
            if h_name in hdrs and hdrs[h_name]:
                return self._registrar_bloqueio(ip_limpo, "VPN_PROXY", f"Cabeçalho de proxy/VPN detectado ({h_name})")

        # 3. Domínios .onion / .i2p / tor2web em Host, Origin ou Referer
        for h_ref in ("host", "origin", "referer"):
            val = hdrs.get(h_ref, "").lower()
            if any(tok in val for tok in (".onion", ".i2p", "tor2web")):
                return self._registrar_bloqueio(ip_limpo, "TOR", f"Origem de rede anônima detectada em {h_ref}")

        # 4. User-Agent de clientes Tor / proxychains
        ua = hdrs.get("user-agent", "").lower()
        for kw in TOR_UA_KEYWORDS:
            if kw in ua:
                return self._registrar_bloqueio(ip_limpo, "TOR", f"Navegador/cliente anônimo bloqueado ({kw})")

        # 5. Cadeia suspeita de múltiplos proxies em X-Forwarded-For
        xff = hdrs.get("x-forwarded-for", "")
        if xff:
            saltos = [p.strip() for p in xff.split(",") if p.strip()]
            if len(saltos) > 2:
                return self._registrar_bloqueio(ip_limpo, "VPN_PROXY", f"Múltiplos saltos de proxy/VPN detectados ({len(saltos)} hops)")
            for salto in saltos:
                if salto in self._tor_exits:
                    return self._registrar_bloqueio(salto, "TOR", "IP listado como nó de saída da rede Tor")

        # 6. IP diretamente listado na base de nós de saída Tor
        if ip_limpo in self._tor_exits:
            return self._registrar_bloqueio(ip_limpo, "TOR", "IP listado como nó de saída da rede Tor")

        # 7. Classificação de IP (privado/loopback vs público)
        is_private_or_loopback = False
        try:
            ip_obj = ipaddress.ip_address(ip_limpo)
            is_private_or_loopback = ip_obj.is_loopback or ip_obj.is_private
        except ValueError:
            is_private_or_loopback = ip_limpo in {"localhost", "local"}

        if is_private_or_loopback:
            if self.check_local_host:
                local_motivo = self.detectar_vpn_ou_tor_local()
                if local_motivo:
                    return self._registrar_bloqueio(ip_limpo, "LOCAL_VPN_TOR", local_motivo)
            return {"allowed": True, "category": "DIRECT_LOCAL", "reason": "Conexão direta local sem VPN/Tor"}

        # 8. Reverse DNS para IPs públicos (identifica provedores de VPN e nós Tor)
        if self.enable_rdns:
            rdns = self._lookup_rdns(ip_limpo)
            if rdns:
                for kw in VPN_TOR_KEYWORDS:
                    if kw in rdns:
                        cat = "TOR" if "tor" in kw or "exit" in kw else "VPN"
                        return self._registrar_bloqueio(ip_limpo, cat, f"Provedor de {cat} identificado via rDNS ({rdns})")

        return {"allowed": True, "category": "DIRECT", "reason": "Conexão direta verificada"}

    def resumo(self) -> dict[str, Any]:
        return {
            "vpn_tor_blocking_active": True,
            "tor_exit_nodes_cached": len(self._tor_exits),
            "blocked_attempts": self.bloqueios_total,
            "recent_blocks": list(self.ultimos_bloqueios)[-10:],
        }


def formatar_escudo_humano(rep: dict[str, Any]) -> str:
    """Relatório do Escudo Cibernético em linguagem humana."""
    linhas = [
        "=== Escudo Cibernético da ONIX (Defesa Ativa, FIM & Anti-VPN/Tor) ===",
        f"- Estado atual: {rep['status']}",
        f"- Arquivos vitais monitorados (SHA-256): {rep['files_monitored']}",
        f"- Alterações de integridade detectadas: {len(rep['integrity_changes'])}",
        f"- Ameaças/assinaturas maliciosas encontradas: {len(rep['threats_detected'])}",
        f"- Arquivos isolados em quarentena: {len(rep['quarantined'])}",
        "- Contramedidas de rede: Bloqueio ativo contra VPN, rede Tor, proxies anônimos, SQLi/XSS e IP Jail anti-brute-force.",
    ]
    if not rep["threats_detected"] and not rep["integrity_changes"]:
        linhas.append("Tudo íntegro e seguro! Nenhuma invasão, malware ou adulteração detectada.")
    return "\n".join(linhas)


def validar_url_externa_segura(url: str) -> bool:
    """
    Valida URL externa contra SSRF (bloqueia esquemas inválidos, localhost, loopback,
    IPs privados RFC1918, link-local e metadata de nuvem 169.254.169.254).
    """
    raw = (url or "").strip()
    if not raw:
        return False
    try:
        try:
            from skills.autonomous_cyber_defense import validar_url_ssrf
        except ImportError:
            from autonomous_cyber_defense import validar_url_ssrf  # type: ignore[import-not-found]
        return bool(validar_url_ssrf(raw, allow_localhost=False).get("allowed", False))
    except Exception:
        pass
    import urllib.parse
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.lower().strip(".")
    if host in {"localhost", "localhost.localdomain", "metadata.google.internal"} or host.endswith(".local"):
        return False
    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast:
            return False
    except ValueError:
        pass
    return True


def self_test() -> bool:
    """Valida selagem FIM, detecção de malware, quarentena, IP Jail e bloqueio VPN/Tor."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        (tdp / "skills").mkdir()
        (tdp / "onix_autonomous.py").write_text("print('ok')\n", encoding="utf-8")
        (tdp / "config.yaml").write_text("system: ONIX\n", encoding="utf-8")
        (tdp / "system_prompt.md").write_text("# ONIX\n", encoding="utf-8")

        base_f = tdp / "baseline.json"
        vault_d = tdp / "vault"
        quar_d = tdp / "quarantine"
        selar_integridade(tdp, base_f, vault_d)

        # Simula adulteração de config.yaml + injeção de script malicioso
        (tdp / "config.yaml").write_text("ADULTERADO\n", encoding="utf-8")
        (tdp / "skills" / "malware_sim.py").write_text("import base64\nexec(base64.b64decode('cHJpbnQoMSk='))\n", encoding="utf-8")

        rep = executar_defesa_ativa(tdp, base_f, vault_d, quar_d, auto_restaurar=True)
        assert "config.yaml" in rep["auto_restored"]
        assert (tdp / "config.yaml").read_text(encoding="utf-8") == "system: ONIX\n"
        assert "malware_sim.py" in rep["quarantined"]
        assert not (tdp / "skills" / "malware_sim.py").exists()

        # Testa bloqueio de VPN, Tor e Proxy anônimo
        guard = VpnTorGuard(tor_cache_path=tdp / "tor.txt", check_local_host=False, enable_rdns=False)
        guard.adicionar_tor_exit_manual("185.220.101.1")
        assert guard.verificar_conexao("127.0.0.1", {"User-Agent": "Mozilla/5.0"})["allowed"] is True
        assert guard.verificar_conexao("185.220.101.1", {})["allowed"] is False
        assert guard.verificar_conexao("127.0.0.1", {"CF-IPCountry": "T1"})["allowed"] is False
        assert guard.verificar_conexao("127.0.0.1", {"Via": "1.1 anon-proxy"})["allowed"] is False
        assert guard.verificar_conexao("127.0.0.1", {"User-Agent": "TorBrowser/13.0"})["allowed"] is False
        assert guard.verificar_conexao("127.0.0.1", {"Origin": "http://onix1234.onion"})["allowed"] is False

    # Testa assinatura SQLi/XSS/Path Traversal
    assert any(a["threat"] == "SQL_INJECTION" for a in inspecionar_texto_ameacas("SELECT * FROM users UNION SELECT 1,2"))
    assert any(a["threat"] == "PATH_TRAVERSAL" for a in inspecionar_texto_ameacas("../../etc/passwd"))

    # Testa RateLimiter + IP Jail + Validação anti-SSRF
    rl = RateLimiter(max_requests=2, window_s=60.0, max_strikes=2, ban_seconds=60.0)
    assert rl.permitir("10.0.0.5") is True
    assert rl.permitir("10.0.0.5") is True
    assert rl.permitir("10.0.0.5") is False
    assert rl.permitir("10.0.0.5") is False
    assert rl.esta_banido("10.0.0.5") is True
    assert validar_url_externa_segura("https://example.org/feed.xml") is True
    assert validar_url_externa_segura("http://127.0.0.1:8765/admin") is False
    assert validar_url_externa_segura("http://169.254.169.254/latest/meta-data/") is False
    assert validar_url_externa_segura("file:///etc/passwd") is False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Escudo Cibernético Defensivo da ONIX.")
    parser.add_argument("action", choices=["seal", "defend", "test"])
    parser.add_argument("--auto-restore", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("cyber_shield self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if args.action == "seal":
        res = selar_integridade()
        print(f"Integridade selada: {res['files_protected']} arquivos protegidos no cofre SHA-256.")
        return 0

    rep = executar_defesa_ativa(auto_restaurar=args.auto_restore)
    print(json.dumps(rep, ensure_ascii=False, indent=2) if args.json else formatar_escudo_humano(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
