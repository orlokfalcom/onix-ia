#!/usr/bin/env python3
"""
ONIX Skill — Interface Web de Produção + Painel Administrativo & LLM (web_ui.py)

Interface web universal em Python stdlib (`http.server`) pronta para uso final:
- Autenticação persistente (SQLite) com papéis (`admin` vs `user`), logout real
  no servidor e alteração de senha;
- Experiência conversacional moderna (Markdown seguro com blocos de código +
  botão copiar, histórico lateral pesquisável com retomar/exportar/excluir,
  anexo de arquivos de texto/código, tema Claro/Escuro, menu responsivo mobile,
  modo incógnito real, voz bidirecional STT/TTS + biometria vocal e feedback 👍/👎);
- Painel Administrativo completo (configuração ao vivo de provedores LLM — Ollama,
  OpenAI, Gemini, Anthropic, Groq, DeepSeek, OpenRouter, Mistral ou Offline —
  com teste de conexão, gestão de usuários e cotas, diagnóstico do sistema,
  Auto-Treino, Fábrica de Modelos, Escudo Cibernético, Radar e Rede Mesh).
"""

from __future__ import annotations

import html as _html
import inspect
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Optional

_ONIX_ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if _ONIX_ROOT_DIR not in sys.path:
    sys.path.insert(0, _ONIX_ROOT_DIR)

_SERVER_STARTED_AT = time.monotonic()
_METRICS_LOCK = threading.Lock()
_HTTP_METRICS: dict[str, int] = {
    "requests_total": 0,
    "status_2xx": 0,
    "status_4xx": 0,
    "status_5xx": 0,
    "waf_blocks_total": 0,
}


def limpar_resposta_sem_html(texto: str) -> str:
    """Remove toda estrutura/tags HTML e entidades, preservando blocos de código Markdown."""
    if not texto:
        return ""
    partes = re.split(r"(```[\s\S]*?```)", texto)
    limpas: list[str] = []
    for idx, parte in enumerate(partes):
        if idx % 2 == 1:
            limpas.append(parte)
            continue
        limpo = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", "", parte)
        limpo = re.sub(r"(?s)<!--.*?-->", "", limpo)
        limpo = re.sub(r"(?i)<br\s*/?>", "\n", limpo)
        limpo = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|section|article|blockquote|pre)>", "\n", limpo)
        limpo = re.sub(r"(?i)<li[^>]*>", "- ", limpo)
        limpo = re.sub(r"</?[a-zA-Z][^>]*>", "", limpo)
        limpo = _html.unescape(limpo)
        limpo = re.sub(r"\r\n?", "\n", limpo)
        limpo = re.sub(r"\n{3,}", "\n\n", limpo)
        limpas.append(limpo)
    return "".join(limpas).strip()


HTML_PAGE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>ONIX v6.0 — Assistente de IA</title>
<link rel="icon" type="image/svg+xml" href="/onix-icon.svg" />
<link rel="alternate icon" type="image/x-icon" href="/favicon.ico" />
<link rel="apple-touch-icon" href="/onix-icon.png" />
<link rel="manifest" href="/manifest.json" />
<style>
  :root {
    color-scheme: dark;
    --bg: #090d16;
    --panel: #111827;
    --card: #172133;
    --card-hover: #1e2a42;
    --border: #25334d;
    --text: #eef2f7;
    --muted: #94a3b8;
    --accent: #3b82f6;
    --accent-soft: rgba(59, 130, 246, 0.16);
    --green: #10b981;
    --warn: #f59e0b;
    --danger: #ef4444;
    --code-bg: #0b1120;
    --user-bubble: #1d3557;
    --user-border: #2b4c7e;
    --shadow: 0 18px 46px rgba(0, 0, 0, 0.45);
  }
  [data-theme="light"] {
    color-scheme: light;
    --bg: #f4f6fb;
    --panel: #ffffff;
    --card: #f8fafc;
    --card-hover: #eef2ff;
    --border: #dbe3f0;
    --text: #0f172a;
    --muted: #475569;
    --accent: #2563eb;
    --accent-soft: rgba(37, 99, 235, 0.10);
    --green: #059669;
    --warn: #d97706;
    --danger: #dc2626;
    --code-bg: #0f172a;
    --user-bubble: #dbeafe;
    --user-border: #93c5fd;
    --shadow: 0 12px 32px rgba(15, 23, 42, 0.10);
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; background: var(--bg); color: var(--text); height: 100vh; overflow: hidden; }
  .hidden { display: none !important; }

  /* Login */
  #loginView { height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; background: radial-gradient(circle at top, #172554 0%, var(--bg) 62%); }
  .login-card { width: 100%; max-width: 410px; background: var(--panel); border: 1px solid var(--border); border-radius: 18px; padding: 30px; box-shadow: var(--shadow); }
  .login-logo { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
  .logo-dot { width: 34px; height: 34px; border-radius: 10px; background: linear-gradient(135deg, #3b82f6, #10b981); display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 900; font-size: 1.05rem; }
  .login-card h1 { margin: 0; color: #60a5fa; font-size: 1.55rem; }
  .login-card p { margin: 0 0 18px; color: var(--muted); font-size: 0.9rem; line-height: 1.5; }
  .field { margin-bottom: 12px; }
  .field label { display: block; font-size: 0.8rem; color: var(--muted); margin-bottom: 5px; font-weight: 600; }
  .field input, .field select, .field textarea { width: 100%; background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 9px; padding: 10px 12px; font-size: 0.92rem; font-family: inherit; }
  .field input:focus, .field select:focus, textarea:focus { outline: 2px solid var(--accent); border-color: var(--accent); }
  .hint { margin-top: 14px; padding: 11px 12px; border-radius: 10px; background: var(--card); border: 1px solid var(--border); font-size: 0.79rem; color: var(--muted); line-height: 1.5; }

  /* Layout Principal */
  #appView { display: flex; height: 100vh; position: relative; }
  aside { width: 292px; background: var(--panel); border-right: 1px solid var(--border); display: flex; flex-direction: column; padding: 14px; gap: 10px; overflow: hidden; flex-shrink: 0; transition: transform 0.22s ease; }
  main { flex: 1; display: flex; flex-direction: column; min-width: 0; background: var(--bg); }
  .backdrop { display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.52); z-index: 35; }
  .backdrop.show { display: block; }
  .brand { font-size: 1.18rem; font-weight: 800; color: #60a5fa; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .badge { font-size: 0.68rem; padding: 3px 8px; border-radius: 999px; font-weight: 700; letter-spacing: 0.04em; }
  .badge.admin { background: #1e3a8a; color: #93c5fd; }
  .badge.user { background: #064e3b; color: #6ee7b7; }
  .btn { background: var(--accent); color: #fff; border: 0; border-radius: 9px; padding: 9px 13px; cursor: pointer; font-weight: 600; font-size: 0.85rem; transition: opacity 0.15s, transform 0.08s; }
  .btn:hover:not(:disabled) { opacity: 0.92; }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn.ghost { background: var(--card); color: var(--text); border: 1px solid var(--border); text-align: left; }
  .btn.ghost:hover:not(:disabled) { background: var(--card-hover); }
  .btn.danger { background: #7f1d1d; color: #fecaca; }
  .btn.small { padding: 5px 9px; font-size: 0.76rem; border-radius: 7px; }
  .icon-btn { background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 9px; padding: 7px 10px; cursor: pointer; font-size: 0.88rem; }
  .icon-btn:hover { background: var(--card-hover); border-color: var(--accent); }
  .section-title { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted); margin-top: 4px; font-weight: 700; }
  .stat-box { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 10px; font-size: 0.79rem; line-height: 1.5; }
  .bar-bg { background: rgba(148, 163, 184, 0.22); height: 6px; border-radius: 999px; overflow: hidden; margin-top: 6px; }
  .bar-fill { background: linear-gradient(90deg, #10b981, #3b82f6); height: 100%; width: 5%; transition: width 0.3s; }

  /* Histórico Lateral */
  .history-wrap { flex: 1; min-height: 90px; display: flex; flex-direction: column; gap: 6px; overflow: hidden; }
  #historySearch { width: 100%; background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 7px 10px; font-size: 0.8rem; }
  #historyList { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 4px; padding-right: 2px; }
  .hist-item { display: flex; align-items: center; gap: 6px; padding: 7px 8px; border-radius: 8px; background: transparent; border: 1px solid transparent; cursor: pointer; font-size: 0.8rem; color: var(--text); }
  .hist-item:hover, .hist-item.active { background: var(--card); border-color: var(--border); }
  .hist-item.active { border-color: var(--accent); background: var(--accent-soft); }
  .hist-title { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .hist-del { background: transparent; border: 0; color: var(--muted); cursor: pointer; font-size: 0.8rem; padding: 2px 4px; border-radius: 4px; opacity: 0.7; }
  .hist-del:hover { color: var(--danger); opacity: 1; }

  /* Header */
  header { padding: 10px 18px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; background: var(--panel); gap: 10px; flex-wrap: wrap; }
  .header-left, .header-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .mobile-only { display: none; }
  .tabs { display: flex; gap: 6px; }
  .tab { background: transparent; border: 1px solid var(--border); color: var(--muted); border-radius: 8px; padding: 6px 12px; cursor: pointer; font-weight: 600; font-size: 0.83rem; }
  .tab.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .incog-banner { background: rgba(245, 158, 11, 0.14); border-bottom: 1px solid rgba(245, 158, 11, 0.35); color: var(--warn); font-size: 0.8rem; padding: 6px 18px; display: flex; justify-content: space-between; align-items: center; }

  /* Chat */
  #chatPane { flex: 1; display: flex; flex-direction: column; min-height: 0; }
  #messages { flex: 1; overflow-y: auto; padding: 22px 24px; display: flex; flex-direction: column; gap: 16px; scroll-behavior: smooth; }
  .welcome-hero { max-width: 780px; margin: 22px auto; text-align: center; }
  .welcome-hero h2 { margin: 0 0 8px; font-size: 1.55rem; }
  .welcome-hero p { margin: 0 0 18px; color: var(--muted); font-size: 0.94rem; }
  .starter-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; text-align: left; }
  .starter-card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 13px 14px; cursor: pointer; transition: border-color 0.15s, transform 0.12s; }
  .starter-card:hover { border-color: var(--accent); transform: translateY(-1px); }
  .starter-card strong { display: block; font-size: 0.88rem; margin-bottom: 4px; color: var(--text); }
  .starter-card span { font-size: 0.79rem; color: var(--muted); line-height: 1.4; }

  .msg { max-width: 840px; padding: 14px 18px; border-radius: 16px; line-height: 1.62; word-break: break-word; font-size: 0.95rem; }
  .msg.user { align-self: flex-end; background: var(--user-bubble); border: 1px solid var(--user-border); border-bottom-right-radius: 5px; }
  .msg.assistant { align-self: flex-start; background: var(--panel); border: 1px solid var(--border); border-bottom-left-radius: 5px; width: min(840px, 100%); }
  .msg-body p { margin: 0 0 10px; }
  .msg-body p:last-child { margin-bottom: 0; }
  .msg-body h1, .msg-body h2, .msg-body h3 { margin: 12px 0 6px; line-height: 1.3; color: #60a5fa; }
  .msg-body h1 { font-size: 1.2rem; } .msg-body h2 { font-size: 1.08rem; } .msg-body h3 { font-size: 1rem; }
  .msg-body ul, .msg-body ol { margin: 6px 0 10px; padding-left: 22px; }
  .msg-body li { margin: 3px 0; }
  .msg-body blockquote { margin: 8px 0; padding: 6px 12px; border-left: 3px solid var(--accent); background: var(--card); border-radius: 0 8px 8px 0; color: var(--muted); }
  .msg-body code.inline-code { background: rgba(148, 163, 184, 0.18); padding: 2px 6px; border-radius: 5px; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.87em; }
  .msg-body a { color: #60a5fa; text-decoration: underline; }
  .code-block { margin: 10px 0; border-radius: 10px; overflow: hidden; border: 1px solid var(--border); background: var(--code-bg); color: #e2e8f0; }
  .code-hdr { display: flex; justify-content: space-between; align-items: center; padding: 6px 12px; background: rgba(255,255,255,0.06); font-size: 0.74rem; color: #94a3b8; font-family: ui-monospace, Consolas, monospace; }
  .code-copy { background: rgba(255,255,255,0.1); color: #e2e8f0; border: 0; border-radius: 6px; padding: 3px 8px; cursor: pointer; font-size: 0.72rem; }
  .code-copy:hover { background: var(--accent); color: #fff; }
  .code-block pre { margin: 0; padding: 12px 14px; overflow-x: auto; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.85rem; line-height: 1.5; }

  .msg .meta { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 0.74rem; color: var(--muted); margin-top: 10px; padding-top: 8px; border-top: 1px solid rgba(148, 163, 184, 0.14); }
  .meta-actions { display: flex; gap: 5px; align-items: center; flex-wrap: wrap; }
  .typing-dots { display: inline-flex; gap: 5px; align-items: center; padding: 4px 2px; }
  .typing-dots span { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); animation: bounce 1.1s infinite ease-in-out; }
  .typing-dots span:nth-child(2) { animation-delay: 0.16s; }
  .typing-dots span:nth-child(3) { animation-delay: 0.32s; }
  @keyframes bounce { 0%, 80%, 100% { transform: scale(0.6); opacity: 0.45; } 40% { transform: scale(1.0); opacity: 1; } }

  .chips { display: flex; gap: 7px; flex-wrap: wrap; padding: 6px 20px 8px; }
  .chip { background: var(--card); border: 1px solid var(--border); color: var(--text); border-radius: 999px; padding: 5px 11px; font-size: 0.78rem; cursor: pointer; }
  .chip:hover { border-color: var(--accent); }
  .chip.active-chip { border-color: var(--warn); color: var(--warn); }

  .attach-bar { padding: 0 20px 6px; display: flex; gap: 8px; flex-wrap: wrap; }
  .attach-pill { display: inline-flex; align-items: center; gap: 6px; background: var(--accent-soft); border: 1px solid var(--accent); color: var(--text); border-radius: 999px; padding: 4px 10px; font-size: 0.78rem; }
  .attach-pill button { background: transparent; border: 0; color: var(--text); cursor: pointer; font-weight: 700; }

  .composer { padding: 12px 18px; border-top: 1px solid var(--border); background: var(--panel); display: flex; gap: 8px; align-items: flex-end; }
  #input { flex: 1; resize: none; background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 12px; padding: 11px 14px; font-size: 0.94rem; font-family: inherit; max-height: 150px; min-height: 46px; }
  .send { background: var(--green); color: #052e16; font-weight: 700; border: 0; border-radius: 11px; padding: 11px 18px; cursor: pointer; height: 46px; }
  .send:disabled { opacity: 0.55; cursor: not-allowed; }

  /* Admin */
  #adminPane, #researchPane, #modelsPane { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 16px; }
  .admin-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 14px; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 13px; padding: 16px; }
  .card h3 { margin: 0 0 12px; font-size: 1rem; color: #60a5fa; }
  .table-scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
  th, td { text-align: left; padding: 9px 8px; border-bottom: 1px solid var(--border); }
  pre.outbox { background: var(--bg); border: 1px solid var(--border); border-radius: 9px; padding: 12px; white-space: pre-wrap; max-height: 240px; overflow: auto; font-size: 0.8rem; line-height: 1.5; }

  /* Modal Conta */
  .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,0.58); display: flex; align-items: center; justify-content: center; padding: 18px; z-index: 60; }
  .modal-box { width: 100%; max-width: 420px; background: var(--panel); border: 1px solid var(--border); border-radius: 15px; padding: 22px; box-shadow: var(--shadow); }
  .modal-box h3 { margin: 0 0 12px; color: #60a5fa; }
  .status-msg { font-size: 0.82rem; margin-top: 8px; min-height: 18px; }

  @media (max-width: 860px) {
    .mobile-only { display: inline-flex; }
    aside { position: fixed; left: 0; top: 0; bottom: 0; z-index: 40; transform: translateX(-105%); box-shadow: var(--shadow); }
    aside.open { transform: translateX(0); }
    #messages { padding: 14px; }
    .chips { padding: 4px 12px 6px; }
    .composer { padding: 10px 12px; }
  }
</style>
</head>
<body>

<!-- TELA DE LOGIN -->
<div id="loginView">
  <div class="login-card">
    <div class="login-logo">
      <div class="logo-dot">O</div>
      <div>
        <h1>ONIX v6.0</h1>
      </div>
    </div>
    <p>Sua assistente de IA local-first pronta para o dia a dia. Entre ou crie sua conta gratuita com e-mail exclusivo.</p>
    <div class="field">
      <label for="loginUser">E-mail ou Usuário</label>
      <input id="loginUser" placeholder="seuemail@exemplo.com" autocomplete="username" />
    </div>
    <div class="field">
      <label for="loginPass">Senha</label>
      <input id="loginPass" type="password" placeholder="mín. 4 caracteres" autocomplete="current-password" />
    </div>
    <div style="display:flex;gap:8px">
      <button id="btnLogin" class="btn" style="flex:1" onclick="fazerLogin()">Entrar</button>
      <button id="btnReg" class="btn ghost" style="flex:1;text-align:center" onclick="cadastrarEmail()">Cadastrar E-mail</button>
    </div>
    <div id="loginErr" style="color:var(--danger);font-size:0.84rem;margin-top:9px;min-height:18px"></div>
    <div class="hint">
      Sessões persistentes e criptografadas, histórico por usuário, suporte a arquivos, modo incógnito e privacidade local-first.
    </div>
  </div>
</div>

<!-- INTERFACE PRINCIPAL -->
<div id="appView" class="hidden">
  <div id="mobileBackdrop" class="backdrop" onclick="fecharSidebarMobile()"></div>
  <aside id="sidebar">
    <div class="brand">
      <span>ONIX <small style="font-size:0.7rem;color:var(--muted)">v6.0</small></span>
      <span id="roleBadge" class="badge user">USER</span>
    </div>
    <div style="display:flex;justify-content:space-between;align-items:center;font-size:0.82rem;color:var(--muted)">
      <span>Olá, <strong id="whoami" style="color:var(--text)">-</strong></span>
      <button class="btn ghost small" onclick="abrirModalConta()">Conta</button>
    </div>
    <button class="btn" onclick="novaConversa()">+ Nova Conversa</button>

    <div class="section-title">Conversas Recentes</div>
    <div class="history-wrap">
      <input id="historySearch" placeholder="Buscar conversas..." oninput="filtrarHistorico()" />
      <div id="historyList"><div style="font-size:0.78rem;color:var(--muted);padding:6px">Nenhuma conversa salva ainda.</div></div>
    </div>

    <div class="section-title">Cota de Tokens (Hoje)</div>
    <div class="stat-box" id="quotaBox">Carregando cota...</div>

    <div class="section-title">Evolução ONIX</div>
    <div class="stat-box" id="evolverBox">Carregando nível...</div>

    <div id="adminSidebar" class="hidden">
      <div class="section-title">Rede Mesh (P2P)</div>
      <div class="stat-box" id="meshBox">Carregando rede...</div>
    </div>

    <div style="display:flex;gap:6px;margin-top:4px">
      <button class="btn ghost small" style="flex:1;text-align:center" onclick="exportarConversaAtual()">Exportar .md</button>
      <button class="btn danger small" style="flex:1;text-align:center" onclick="sair()">Sair</button>
    </div>
  </aside>

  <main>
    <header>
      <div class="header-left">
        <button class="icon-btn mobile-only" onclick="abrirSidebarMobile()" title="Menu">☰</button>
        <div class="tabs">
          <button id="tabChat" class="tab active" onclick="trocarAba('chat')">Conversa</button>
          <button id="tabResearch" class="tab" onclick="trocarAba('research')">🌐 Pesquisa & Blueprints</button>
          <button id="tabModels" class="tab" onclick="trocarAba('models')">🤖 Modelos & Motores</button>
          <button id="tabAdmin" class="tab hidden" onclick="trocarAba('admin')">Painel Admin</button>
        </div>
      </div>
      <div class="header-right">
        <div id="envStatus" style="font-size:0.79rem;color:var(--muted)">Carregando...</div>
        <button id="btnTheme" class="icon-btn" onclick="alternarTema()" title="Alternar tema Claro/Escuro">🌓</button>
      </div>
    </header>

    <div id="incogBanner" class="incog-banner hidden">
      <span>🕶️ <strong>Modo Incógnito ativo:</strong> esta conversa não é salva no histórico nem na memória semântica.</span>
      <button class="btn ghost small" onclick="alternarIncognitoWeb()">Desativar</button>
    </div>

    <!-- ABA CHAT -->
    <section id="chatPane">
      <div id="messages"></div>

      <div class="chips">
        <button class="chip" onclick="usarSugestao('Pulso do sistema')">⚡ Pulso</button>
        <button class="chip" onclick="usarSugestao('Que horas são?')">🕒 Hora Certa</button>
        <button class="chip" onclick="usarSugestao('mostrar hardware')">🖥️ Hardware</button>
        <button id="btnModoWeb" class="chip" onclick="ciclarModoOnix()">✦ Modo: Foco</button>
        <button id="btnVoz" class="chip" onclick="alternarVozJarvis()">🔇 Voz: OFF</button>
        <button id="btnEscuta" class="chip" onclick="alternarEscutaJarvis()">👂 Escuta "ONIX": OFF</button>
        <button id="btnCadVoz" class="chip" onclick="cadastrarMinhaVoz()">🧬 Cadastrar Voz</button>
        <button id="btnVerVoz" class="chip" onclick="verificarMinhaVoz()">🔍 Verificar Voz</button>
        <button id="btnIncogWeb" class="chip" onclick="alternarIncognitoWeb()">🕶️ Incógnito: OFF</button>
        <button class="chip" onclick="trocarAba('research')">🌐 Pesquisar & Aprender</button>
        <button class="chip" onclick="window.open('/neural-map','_blank')">🧠 Mapa Neural</button>
        <button class="chip" onclick="window.open('/product/guard','_blank')">🛡️ Sovereign Guard</button>
        <button class="chip" onclick="window.open('/ute/capability-center','_blank')">🧭 Capability Center</button>
        <button class="chip" onclick="window.open('/educa','_blank')">🎓 ONIX Educa</button>
        <button class="chip" onclick="window.open('/creative','_blank')">🎨 ONIX Creative</button>
      </div>

      <div id="attachBar" class="attach-bar hidden"></div>

      <div class="composer">
        <input id="fileInput" type="file" class="hidden" accept=".txt,.md,.py,.js,.ts,.json,.csv,.log,.yaml,.yml,.sql,.html,.css,.xml" onchange="anexarArquivo(event)" />
        <button class="icon-btn" style="height:46px" onclick="document.getElementById('fileInput').click()" title="Anexar arquivo de texto ou código (até 60 KB)">📎</button>
        <textarea id="input" rows="1" placeholder="Pergunte qualquer coisa à ONIX... (Enter envia • Shift+Enter quebra linha)"></textarea>
        <button id="btnMic" class="icon-btn" style="height:46px" onclick="falarComMicrofone()" title="Falar por voz (pt-BR)">🎙️</button>
        <button id="btnSend" class="send" onclick="enviar()">Enviar</button>
      </div>
    </section>

    <!-- ABA PESQUISA ONLINE AUTÔNOMA & BLUEPRINTS -->
    <section id="researchPane" class="hidden">
      <div class="card">
        <h3>🌐 Pesquisa Online Autônoma, Estrutura de Desenvolvimento & Memória Permanente</h3>
        <p style="font-size:0.86rem;color:var(--muted);margin-top:0">
          A ONIX consulta primeiro sua memória permanente local (SQLite FTS5). Se o assunto for novo, pesquisa em paralelo em até 10 fontes abertas com anti-SSRF/anti-Injection, cria sua própria estrutura de desenvolvimento (módulos, contratos, roadmap e riscos) e aprende para nunca precisar buscar novamente.
        </p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
          <input id="researchTopicInput" style="flex:1;min-width:240px;padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text)" placeholder="Digite qualquer assunto técnico, científico ou arquitetural (ex.: Arquitetura Zero Trust, Computação Quântica...)" onkeydown="if(event.key==='Enter'){executarPesquisaWeb();}" />
          <label style="display:flex;align-items:center;gap:6px;font-size:0.84rem;color:var(--muted)">
            <input id="researchForceRefresh" type="checkbox" style="width:auto" /> Forçar busca online
          </label>
          <button id="btnRunResearch" class="btn" onclick="executarPesquisaWeb()">🔎 Pesquisar, Estruturar & Aprender</button>
        </div>
        <div id="researchBadge" style="font-size:0.82rem;margin-bottom:8px;color:var(--muted)">Pronto para pesquisar usando todos os recursos do sistema.</div>
        <div id="researchResultBox" class="outbox" style="white-space:pre-wrap;min-height:140px">Nenhuma pesquisa executada nesta sessão ainda.</div>
      </div>

      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px">
          <h3 style="margin:0">📚 Conhecimento Permanente Já Aprendido (0 buscas online)</h3>
          <button class="btn ghost small" onclick="carregarTopicosAprendidos()">🔄 Atualizar Lista</button>
        </div>
        <div id="learnedTopicsList" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px">
          <div style="color:var(--muted);font-size:0.85rem">Carregando tópicos aprendidos...</div>
        </div>
      </div>
    </section>

    <!-- ABA MODELOS & MOTORES (LOCAL + ONLINE + DESTILAÇÃO) -->
    <section id="modelsPane" class="hidden">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">
          <h3 style="margin:0">🤖 Catálogo Híbrido Multi-Modelo (Armazenados + Online Compatíveis)</h3>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn ghost small" onclick="carregarCatalogoModelos()">🔄 Atualizar Catálogo</button>
            <button id="btnDistillOwn" class="btn small" onclick="aprimorarModelosPropriosWeb()">✨ Aprimorar Modelos Próprios (Destilação + Auto-Treino v6)</button>
          </div>
        </div>
        <div id="modelsSummary" style="font-size:0.84rem;color:var(--muted);margin-bottom:10px">Carregando modelos locais e online...</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
          <input id="routeTestInput" style="flex:1;min-width:220px;padding:9px 12px;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text)" placeholder="Teste o Pipeline Completo Multi-Motor + Alternância de Modelos (ex.: Calcule 25*4 e explique arquitetura segura)" onkeydown="if(event.key==='Enter'){testarRoteamentoMultiMotor();}" />
          <button class="btn ghost" onclick="testarRoteamentoMultiMotor()">⚡ Executar Pipeline Completo</button>
        </div>
        <pre id="modelsActionOut" class="outbox" style="min-height:80px">O ONIX alterna automaticamente entre todos os modelos disponíveis (próprios, Ollama, LM Studio e APIs online) usando todos os motores cognitivos e destilando respostas para melhorar seus próprios modelos.</pre>
      </div>
      <div class="card">
        <h3 style="margin-top:0">📋 Todos os Modelos Compatíveis</h3>
        <div id="modelsGrid" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:10px"></div>
      </div>
    </section>

    <!-- ABA ADMINISTRATIVA -->
    <section id="adminPane" class="hidden">
      <div class="admin-grid">
        <!-- Motor de IA / Provedores LLM -->
        <div class="card">
          <h3>🤖 Motor de IA & Provedores LLM</h3>
          <div class="field">
            <label for="llmProvider">Provedor Ativo</label>
            <select id="llmProvider" onchange="aoTrocarProvedorLLM()"></select>
          </div>
          <div class="field">
            <label for="llmModel">Modelo (opcional — usa padrão se vazio)</label>
            <input id="llmModel" placeholder="ex.: qwen2.5-coder:1.5b, gpt-4o-mini, gemini-2.0-flash" />
          </div>
          <div class="field">
            <label for="llmBaseUrl">URL Base (opcional)</label>
            <input id="llmBaseUrl" placeholder="http://127.0.0.1:11434 ou endpoint OpenAI-compat" />
          </div>
          <div class="field">
            <label for="llmApiKey">Chave de API (armazenada localmente, mascarada)</label>
            <input id="llmApiKey" type="password" placeholder="Deixe vazio para manter a chave atual" />
          </div>
          <div style="display:flex;gap:8px">
            <div class="field" style="flex:1"><label for="llmTemp">Temperatura</label><input id="llmTemp" type="number" step="0.05" min="0" max="1.5" value="0.35" /></div>
            <div class="field" style="flex:1"><label for="llmMaxTok">Máx. Tokens</label><input id="llmMaxTok" type="number" step="64" min="128" max="4096" value="900" /></div>
          </div>
          <div class="field" style="display:flex;align-items:center;gap:8px">
            <input id="llmWebFb" type="checkbox" checked style="width:auto" />
            <label for="llmWebFb" style="margin:0">Permitir consulta limpa Wikipedia/Web no modo offline</label>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn" onclick="salvarConfigLLM()">Salvar Motor</button>
            <button class="btn ghost" onclick="testarConfigLLM()">Testar Conexão</button>
          </div>
          <div id="llmStatusMsg" class="status-msg" style="color:var(--muted)"></div>
        </div>

        <!-- Controles Autônomos -->
        <div class="card">
          <h3>⚙️ Controles Autônomos & Diagnóstico</h3>
          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px">
            <button class="btn ghost" onclick="carregarDiagnostico()">🩺 Diagnóstico</button>
            <button class="btn ghost" onclick="executarAutoTreinoV6Web()">🧬 Auto-Treinar v6 (Promotion Gate)</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/train','Auto-treinando no disco...')">📚 Auto-Treinar Disco</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/forge','Forjando modelos próprios...')">🔨 Forjar Modelos</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/shield','Executando Escudo Cibernético...')">🛡️ Escudo Cibernético</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/radar','Buscando novas IAs no GitHub...')">📡 Radar de IAs</button>
          </div>
          <pre id="adminOut" class="outbox">Pronto para comandos administrativos.</pre>
        </div>

        <!-- Mesh -->
        <div class="card">
          <h3>🌐 Conectar Nova Célula Mesh (P2P)</h3>
          <div class="field">
            <label for="peerUrl">Endereço de outro dispositivo ONIX</label>
            <input id="peerUrl" placeholder="http://192.168.1.20:8765" />
          </div>
          <button class="btn" onclick="conectarCelula()">Conectar Célula</button>
        </div>

        <!-- Criar Usuário -->
        <div class="card">
          <h3>👤 Criar Novo Usuário</h3>
          <div class="field"><label>Usuário</label><input id="newU" placeholder="joao" /></div>
          <div class="field"><label>Senha</label><input id="newP" type="password" placeholder="mín. 4 caracteres" /></div>
          <div class="field">
            <label>Perfil</label>
            <select id="newR"><option value="user">Usuário (chat + cota)</option><option value="admin">Administrador (total)</option></select>
          </div>
          <div class="field"><label>Limite diário de tokens</label><input id="newL" type="number" value="2000" /></div>
          <button class="btn" onclick="criarUsuario()">Criar Usuário</button>
        </div>
      </div>

      <div class="card">
        <h3>👥 Usuários Cadastrados e Cotas</h3>
        <div class="table-scroll">
          <table>
            <thead><tr><th>Usuário</th><th>Perfil</th><th>Uso hoje / Limite</th><th>Status</th><th>Ações</th></tr></thead>
            <tbody id="usersTable"></tbody>
          </table>
        </div>
      </div>
    </section>
  </main>
</div>

<!-- MODAL MINHA CONTA -->
<div id="accountModal" class="modal-bg hidden" onclick="if(event.target===this)fecharModalConta()">
  <div class="modal-box">
    <h3>Minha Conta</h3>
    <div id="accountInfo" class="stat-box" style="margin-bottom:14px"></div>
    <div class="field"><label>Senha Atual</label><input id="oldPwd" type="password" /></div>
    <div class="field"><label>Nova Senha (mín. 6 caracteres)</label><input id="newPwd" type="password" /></div>
    <div id="pwdStatus" class="status-msg"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:12px">
      <button class="btn ghost" onclick="fecharModalConta()">Fechar</button>
      <button class="btn" onclick="alterarMinhaSenha()">Alterar Senha</button>
    </div>
  </div>
</div>

<script>
let authToken = localStorage.getItem('onix_token') || '';
let currentUser = null;
let sessionId = 'chat_' + Date.now();
let enviandoAgora = false;
let sessoesCache = [];
let arquivoAnexado = null;
let llmProvidersCatalog = {};
let ultimaPerguntaUsuario = '';

// Tema Claro/Escuro persistido
(function initTheme() {
  const t = localStorage.getItem('onix_theme') || 'dark';
  if (t === 'light') document.documentElement.setAttribute('data-theme', 'light');
})();

function alternarTema() {
  const atual = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
  const prox = atual === 'light' ? 'dark' : 'light';
  if (prox === 'light') document.documentElement.setAttribute('data-theme', 'light');
  else document.documentElement.removeAttribute('data-theme');
  localStorage.setItem('onix_theme', prox);
}

function abrirSidebarMobile() {
  document.getElementById('sidebar').classList.add('open');
  document.getElementById('mobileBackdrop').classList.add('show');
}
function fecharSidebarMobile() {
  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('mobileBackdrop').classList.remove('show');
}

function headersAuth() {
  return { 'Content-Type': 'application/json', 'X-Onix-Token': authToken };
}

async function fetchJsonSeguro(url, opts = {}) {
  const r = await fetch(url, opts);
  let d = {};
  try { d = await r.json(); } catch (e) { d = { error: 'Resposta inválida do servidor (HTTP ' + r.status + ').' }; }
  return { r, d };
}

async function api(url, opts = {}) {
  const mergedHeaders = Object.assign({}, headersAuth(), opts.headers || {});
  const { r, d } = await fetchJsonSeguro(url, Object.assign({}, opts, { headers: mergedHeaders }));
  if (!r.ok) {
    throw new Error((d && d.error) ? d.error : ('Erro HTTP ' + r.status));
  }
  return d;
}

async function fazerLogin() {
  const username = document.getElementById('loginUser').value.trim();
  const password = document.getElementById('loginPass').value;
  document.getElementById('loginErr').textContent = '';
  const btn = document.getElementById('btnLogin');
  btn.disabled = true;
  try {
    const { r, d } = await fetchJsonSeguro('/api/auth/login', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username, password, cores: navigator.hardwareConcurrency || 2})
    });
    if (!r.ok) {
      document.getElementById('loginErr').textContent = d.error || 'Usuário ou senha inválidos.';
      return;
    }
    authToken = d.token;
    localStorage.setItem('onix_token', authToken);
    iniciarSessaoUI(d);
  } catch (e) {
    document.getElementById('loginErr').textContent = 'Não foi possível conectar ao servidor ONIX.';
  } finally {
    btn.disabled = false;
  }
}

async function cadastrarEmail() {
  const email = document.getElementById('loginUser').value.trim();
  const password = document.getElementById('loginPass').value;
  document.getElementById('loginErr').textContent = '';
  const btn = document.getElementById('btnReg');
  btn.disabled = true;
  try {
    const { r, d } = await fetchJsonSeguro('/api/auth/register', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({email, password, cores: navigator.hardwareConcurrency || 2})
    });
    if (!r.ok) {
      document.getElementById('loginErr').textContent = d.error || 'Não foi possível cadastrar este e-mail.';
      return;
    }
    authToken = d.token;
    localStorage.setItem('onix_token', authToken);
    iniciarSessaoUI(d);
  } catch (e) {
    document.getElementById('loginErr').textContent = 'Erro de rede ao cadastrar.';
  } finally {
    btn.disabled = false;
  }
}

async function sair() {
  if (authToken) {
    try { await fetch('/api/auth/logout', { method: 'POST', headers: headersAuth() }); } catch (e) {}
  }
  if ('speechSynthesis' in window) { try { window.speechSynthesis.cancel(); } catch (e) {} }
  authToken = '';
  currentUser = null;
  localStorage.removeItem('onix_token');
  fecharSidebarMobile();
  document.getElementById('appView').classList.add('hidden');
  document.getElementById('loginView').classList.remove('hidden');
}

function iniciarSessaoUI(user) {
  currentUser = user;
  document.getElementById('loginView').classList.add('hidden');
  document.getElementById('appView').classList.remove('hidden');
  document.getElementById('whoami').textContent = user.username;
  const badge = document.getElementById('roleBadge');
  badge.textContent = user.role === 'admin' ? 'ADMIN' : 'USUÁRIO';
  badge.className = 'badge ' + (user.role === 'admin' ? 'admin' : 'user');

  const ehAdmin = user.role === 'admin';
  document.getElementById('tabAdmin').classList.toggle('hidden', !ehAdmin);
  document.getElementById('adminSidebar').classList.toggle('hidden', !ehAdmin);
  atualizarBotaoVoz();
  trocarAba('chat');
  novaConversa();
  atualizarStatus();
  carregarHistoricoSessoes();
  if (ehAdmin) {
    carregarUsuarios();
    carregarConfigLLM();
  }
  if (new URLSearchParams(window.location.search).get('voice') === '1' && !jarvisEscutaAtiva) {
    setTimeout(() => { try { alternarEscutaJarvis(); } catch (e) {} }, 1200);
  }
}

function trocarAba(aba) {
  document.getElementById('chatPane').classList.toggle('hidden', aba !== 'chat');
  document.getElementById('researchPane').classList.toggle('hidden', aba !== 'research');
  document.getElementById('modelsPane').classList.toggle('hidden', aba !== 'models');
  document.getElementById('adminPane').classList.toggle('hidden', aba !== 'admin');
  document.getElementById('tabChat').classList.toggle('active', aba === 'chat');
  document.getElementById('tabResearch').classList.toggle('active', aba === 'research');
  document.getElementById('tabModels').classList.toggle('active', aba === 'models');
  document.getElementById('tabAdmin').classList.toggle('active', aba === 'admin');
  fecharSidebarMobile();
  if (aba === 'research') {
    carregarTopicosAprendidos();
  }
  if (aba === 'models') {
    carregarCatalogoModelos();
  }
  if (aba === 'admin') {
    carregarUsuarios();
    carregarConfigLLM();
  }
}

async function carregarCatalogoModelos() {
  const sum = document.getElementById('modelsSummary');
  const grid = document.getElementById('modelsGrid');
  if (!grid) return;
  try {
    const r = await api('/api/v1/models/catalog');
    const s = r.summary || {};
    const d = r.distillation || {};
    if (sum) {
      sum.textContent =
        `Total catalogado: ${s.total_cataloged || 0} modelos | Prontos agora (READY): ${s.ready_now || 0} | ` +
        `Locais/Próprios: ${s.local_and_own || 0} | Online compatíveis: ${s.online_compatible || 0} | ` +
        `Traces destilados: ${d.traces_total || 0} (${d.traces_pending || 0} pendentes) | Upgrades próprios: ${d.upgrades_completed || 0}`;
    }
    grid.innerHTML = (r.models || []).map(m => {
      const cor = m.status === 'READY' ? 'var(--green)' : (m.status === 'STORED' ? 'var(--accent)' : 'var(--warn)');
      return (
        `<div style="border:1px solid var(--border);border-radius:10px;padding:10px;background:var(--bg)">` +
        `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px">` +
        `<strong style="font-size:0.88rem">${escapeHtml(m.id)}</strong>` +
        `<span style="font-size:0.72rem;font-weight:700;color:${cor}">${escapeHtml(m.status)}</span></div>` +
        `<div style="font-size:0.76rem;color:var(--muted);margin-top:4px">${escapeHtml(m.origin)} • ${(m.specialties || []).join(', ')}</div>` +
        `<div style="font-size:0.76rem;margin-top:4px">${escapeHtml(m.details || '')}</div>` +
        `</div>`
      );
    }).join('');
  } catch (e) {
    if (sum) sum.textContent = 'Erro ao carregar catálogo: ' + String(e);
  }
}

async function testarRoteamentoMultiMotor() {
  const inp = document.getElementById('routeTestInput');
  const out = document.getElementById('modelsActionOut');
  const txt = (inp ? inp.value : '').trim();
  if (!txt) return;
  if (out) out.textContent = 'Executando Pipeline Cognitivo Completo Multi-Motor + Alternância de Modelos...';
  try {
    const r = await api('/api/v1/models/route', { method: 'POST', body: JSON.stringify({ text: txt }) });
    if (out) out.textContent = JSON.stringify(r, null, 2);
    carregarCatalogoModelos();
  } catch (e) {
    if (out) out.textContent = 'Erro: ' + String(e);
  }
}

async function aprimorarModelosPropriosWeb() {
  const out = document.getElementById('modelsActionOut');
  const btn = document.getElementById('btnDistillOwn');
  if (btn) { btn.disabled = true; btn.textContent = '⏳ Aprimorando modelos próprios...'; }
  if (out) out.textContent = 'Consumindo traces destilados + executando Auto-Treino v6 (Promotion Gate) + atualizando Modelfiles...';
  try {
    const r = await api('/api/v1/models/distill', { method: 'POST', body: JSON.stringify({ epochs: 16 }) });
    if (out) out.textContent = JSON.stringify(r, null, 2);
    carregarCatalogoModelos();
  } catch (e) {
    if (out) out.textContent = 'Erro: ' + String(e);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '✨ Aprimorar Modelos Próprios (Destilação + Auto-Treino v6)'; }
  }
}

async function executarPesquisaWeb(temaDireto) {
  const inp = document.getElementById('researchTopicInput');
  const topic = (temaDireto || (inp ? inp.value : '') || '').trim();
  if (!topic) return;
  const force = !temaDireto && Boolean(document.getElementById('researchForceRefresh')?.checked);
  const btn = document.getElementById('btnRunResearch');
  const badge = document.getElementById('researchBadge');
  const box = document.getElementById('researchResultBox');
  if (btn) { btn.disabled = true; btn.textContent = '⏳ Pesquisando & Estruturando...'; }
  if (badge) badge.textContent = 'Consultando memória permanente local e fontes online (multi-core)...';
  try {
    const r = await api('/api/v1/knowledge/research', {
      method: 'POST',
      body: JSON.stringify({ topic, force_refresh: force })
    });
    if (r.ok) {
      const modo = r.from_cache
        ? `⚡ MEMÓRIA PERMANENTE LOCAL (0 buscas online • hit #${r.cache_hits || 1} • ${r.latency_ms} ms)`
        : `🌐 PESQUISA ONLINE NOVA (${(r.sources_consulted || []).length} fontes: ${(r.sources_consulted || []).join(', ')} • ${r.latency_ms} ms • aprendido permanentemente)`;
      if (badge) badge.textContent = modo;
      const bp = r.blueprint || {};
      const mods = (bp.modules || []).map(m => `  • ${m.path} — ${m.responsibility}\\n    Contratos: ${(m.contracts || []).join(', ')}`).join('\\n');
      const road = (bp.roadmap || []).map(p => `  • ${p.phase}: ${(p.deliverables || []).join('; ')}`).join('\\n');
      if (box) {
        box.textContent =
          `ASSUNTO: ${r.topic} | DOMÍNIO: ${r.domain} | STACK: ${(bp.detected_technologies || []).join(', ')}\\n` +
          `BLUEPRINT EM DISCO: ${r.blueprint_dir}\\n\\n` +
          `SÍNTESE CONSOLIDADA:\\n${r.summary}\\n\\n` +
          `ESTRUTURA DE DESENVOLVIMENTO GERADA PELA ONIX:\\n${mods}\\n\\n` +
          `ROADMAP INCREMENTAL:\\n${road}`;
      }
      carregarTopicosAprendidos();
    } else {
      if (badge) badge.textContent = 'Falha na pesquisa.';
      if (box) box.textContent = r.error || 'Erro desconhecido.';
    }
  } catch (e) {
    if (badge) badge.textContent = 'Erro de comunicação.';
    if (box) box.textContent = String(e);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '🔎 Pesquisar, Estruturar & Aprender'; }
  }
}

async function carregarTopicosAprendidos() {
  const cont = document.getElementById('learnedTopicsList');
  if (!cont) return;
  try {
    const r = await api('/api/v1/knowledge/topics');
    const tops = r.topics || [];
    if (!tops.length) {
      cont.innerHTML = '<div style="color:var(--muted);font-size:0.85rem">Nenhum assunto aprendido ainda. Faça sua primeira pesquisa acima!</div>';
      return;
    }
    cont.innerHTML = tops.map(t => (
      `<div style="border:1px solid var(--border);border-radius:10px;padding:10px;background:var(--bg);cursor:pointer" onclick="executarPesquisaWeb(${JSON.stringify(t.topic).replace(/"/g,'&quot;')})">` +
      `<div style="font-weight:700;font-size:0.9rem">${escapeHtml(t.topic)}</div>` +
      `<div style="font-size:0.78rem;color:var(--muted);margin-top:4px">${escapeHtml(t.domain)} • ${t.evidence_count} evidências • ${t.cache_hits} acessos locais</div>` +
      `</div>`
    )).join('');
  } catch (e) {
    cont.innerHTML = `<div style="color:var(--danger);font-size:0.84rem">Erro ao carregar tópicos: ${escapeHtml(String(e))}</div>`;
  }
}

async function executarAutoTreinoV6Web() {
  const out = document.getElementById('adminOut');
  if (out) out.textContent = 'Executando Auto-Treinamento Adaptativo v6.0 (Hard-Example Mining + Cosine Annealing + Promotion Gate)...';
  try {
    const r = await api('/api/v1/auto-train', { method: 'POST', body: JSON.stringify({ epochs: 16 }) });
    if (out) out.textContent = JSON.stringify(r, null, 2);
  } catch (e) {
    if (out) out.textContent = 'Erro no Auto-Treino v6.0: ' + String(e);
  }
}

function escapeHtml(txt) {
  return String(txt || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function limparTextoSemHtml(txt) {
  return String(txt || '').replace(/\\r\\n?/g, '\\n').replace(/\\n{3,}/g, '\\n\\n').trim();
}

// Renderizador Markdown seguro (escapa HTML antes de qualquer formatação — zero XSS)
function renderMarkdownSeguro(texto) {
  const src = limparTextoSemHtml(texto);
  const blocosCodigo = [];
  const comPlaceholders = src.replace(/```([a-zA-Z0-9_+-]*)\\n?([\\s\\S]*?)```/g, (_, lang, code) => {
    const idx = blocosCodigo.length;
    blocosCodigo.push({ lang: (lang || 'código').toLowerCase(), code: code.replace(/\\n$/, '') });
    return `@@CODEBLOCK_${idx}@@`;
  });

  const formatInline = (s) => {
    let h = escapeHtml(s);
    h = h.replace(/`([^`\\n]+)`/g, '<code class="inline-code">$1</code>');
    h = h.replace(/\\*\\*([^*\\n]+)\\*\\*/g, '<strong>$1</strong>');
    h = h.replace(/(^|[\\s(])\\*([^*\\n]+)\\*(?=[\\s).,!?]|$)/g, '$1<em>$2</em>');
    h = h.replace(/(https?:\\/\\/[^\\s<)"']+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
    return h;
  };

  const linhas = comPlaceholders.split('\\n');
  let htmlOut = '';
  let emUl = false;
  let emOl = false;

  const fecharListas = () => {
    if (emUl) { htmlOut += '</ul>'; emUl = false; }
    if (emOl) { htmlOut += '</ol>'; emOl = false; }
  };

  for (const ln of linhas) {
    const trim = ln.trim();
    const mCode = trim.match(/^@@CODEBLOCK_(\\d+)@@$/);
    if (mCode) {
      fecharListas();
      const b = blocosCodigo[Number(mCode[1])];
      const safeCode = escapeHtml(b.code);
      const safeLang = escapeHtml(b.lang);
      htmlOut += `<div class="code-block"><div class="code-hdr"><span>${safeLang}</span><button class="code-copy" onclick="copiarBlocoCodigo(this)">Copiar código</button></div><pre><code>${safeCode}</code></pre></div>`;
      continue;
    }
    if (!trim) {
      fecharListas();
      continue;
    }
    if (/^###\\s+/.test(trim)) {
      fecharListas();
      htmlOut += '<h3>' + formatInline(trim.replace(/^###\\s+/, '')) + '</h3>';
    } else if (/^##\\s+/.test(trim)) {
      fecharListas();
      htmlOut += '<h2>' + formatInline(trim.replace(/^##\\s+/, '')) + '</h2>';
    } else if (/^#\\s+/.test(trim)) {
      fecharListas();
      htmlOut += '<h1>' + formatInline(trim.replace(/^#\\s+/, '')) + '</h1>';
    } else if (/^>\\s+/.test(trim)) {
      fecharListas();
      htmlOut += '<blockquote>' + formatInline(trim.replace(/^>\\s+/, '')) + '</blockquote>';
    } else if (/^[-*]\\s+/.test(trim)) {
      if (emOl) { htmlOut += '</ol>'; emOl = false; }
      if (!emUl) { htmlOut += '<ul>'; emUl = true; }
      htmlOut += '<li>' + formatInline(trim.replace(/^[-*]\\s+/, '')) + '</li>';
    } else if (/^\\d+\\.\\s+/.test(trim)) {
      if (emUl) { htmlOut += '</ul>'; emUl = false; }
      if (!emOl) { htmlOut += '<ol>'; emOl = true; }
      htmlOut += '<li>' + formatInline(trim.replace(/^\\d+\\.\\s+/, '')) + '</li>';
    } else {
      fecharListas();
      htmlOut += '<p>' + formatInline(trim) + '</p>';
    }
  }
  fecharListas();
  return htmlOut || '<p></p>';
}

function copiarBlocoCodigo(btn) {
  const pre = btn.closest('.code-block')?.querySelector('pre');
  if (!pre) return;
  navigator.clipboard?.writeText(pre.textContent || '');
  btn.textContent = 'Copiado!';
  setTimeout(() => { btn.textContent = 'Copiar código'; }, 1300);
}

function renderWelcomeHero() {
  const box = document.getElementById('messages');
  const nome = currentUser ? (currentUser.username === 'orlokfalcom' ? 'Orlok' : currentUser.username) : '';
  const hero = document.createElement('div');
  hero.id = 'welcomeHero';
  hero.className = 'welcome-hero';
  hero.innerHTML =
    `<h2>Olá${nome ? ', ' + escapeHtml(nome) : ''}! Como posso ajudar?</h2>` +
    `<p>Sou a ONIX v6.0 — pergunte, cole um erro, anexe um arquivo ou escolha um atalho abaixo.</p>` +
    `<div class="starter-grid">` +
      `<div class="starter-card" onclick="usarSugestao('Crie uma função em Python para validar CPF')"><strong>💻 Gerar Código</strong><span>Função Python completa, tipada e pronta para uso</span></div>` +
      `<div class="starter-card" onclick="usarSugestao('Explique o que é inteligência artificial de forma simples')"><strong>📚 Explicar Conceito</strong><span>Respostas claras e diretas sobre qualquer tema</span></div>` +
      `<div class="starter-card" onclick="usarSugestao('Me ajude a organizar meu dia de trabalho')"><strong>📋 Organizar Rotina</strong><span>Plano prático de foco, prioridades e lembretes</span></div>` +
      `<div class="starter-card" onclick="usarSugestao('Analisar mensagem: Urgente! Sua conta será bloqueada, clique http://bit.ly/x e informe sua senha')"><strong>🛡️ Detectar Golpes</strong><span>Análise instantânea de phishing e engenharia social</span></div>` +
    `</div>`;
  box.appendChild(hero);
}

function addMsg(role, text, meta='', perguntaRef='') {
  const hero = document.getElementById('welcomeHero');
  if (hero) hero.remove();

  const el = document.createElement('div');
  el.className = 'msg ' + role;
  const body = document.createElement('div');
  body.className = 'msg-body';
  if (role === 'assistant') {
    body.innerHTML = renderMarkdownSeguro(text);
  } else {
    body.style.whiteSpace = 'pre-wrap';
    body.textContent = String(text || '');
  }
  el.appendChild(body);
  el.dataset.rawText = String(text || '');
  el.dataset.question = String(perguntaRef || '');

  const m = document.createElement('div');
  m.className = 'meta';
  const span = document.createElement('span');
  span.textContent = meta || (role === 'user' ? 'Você' : 'ONIX');
  m.appendChild(span);

  if (role === 'assistant') {
    const acts = document.createElement('div');
    acts.className = 'meta-actions';

    const cp = document.createElement('button');
    cp.className = 'btn ghost small';
    cp.textContent = 'Copiar';
    cp.onclick = () => {
      navigator.clipboard?.writeText(el.dataset.rawText || body.textContent || '');
      cp.textContent = 'Copiado!';
      setTimeout(() => cp.textContent = 'Copiar', 1200);
    };
    acts.appendChild(cp);

    const spk = document.createElement('button');
    spk.className = 'btn ghost small';
    spk.textContent = '🔊';
    spk.title = 'Ouvir resposta';
    spk.onclick = () => falarRespostaForcada(el.dataset.rawText || body.textContent || '');
    acts.appendChild(spk);

    const up = document.createElement('button');
    up.className = 'btn ghost small';
    up.textContent = '👍';
    up.title = 'Resposta útil';
    up.onclick = () => enviarFeedback(el, 'up', up);
    acts.appendChild(up);

    const dn = document.createElement('button');
    dn.className = 'btn ghost small';
    dn.textContent = '👎';
    dn.title = 'Sugerir melhoria/correção';
    dn.onclick = () => enviarFeedback(el, 'down', dn);
    acts.appendChild(dn);

    m.appendChild(acts);
  }
  el.appendChild(m);

  const box = document.getElementById('messages');
  box.appendChild(el);
  box.scrollTop = box.scrollHeight;
  return {el, body, metaSpan: span};
}

async function enviarFeedback(msgEl, rating, btnEl) {
  let correction = '';
  if (rating === 'down') {
    const c = prompt('Como você gostaria que a ONIX respondesse a esta pergunta? (Opcional — ajuda a ONIX a aprender)');
    if (c === null) return;
    correction = c.trim();
  }
  try {
    const { r } = await fetchJsonSeguro('/api/chat/feedback', {
      method: 'POST',
      headers: headersAuth(),
      body: JSON.stringify({
        question: msgEl.dataset.question || ultimaPerguntaUsuario,
        reply: msgEl.dataset.rawText || '',
        rating,
        correction
      })
    });
    if (r.ok) btnEl.textContent = rating === 'up' ? '👍✓' : '👎✓';
  } catch (e) {}
}

function novaConversa() {
  sessionId = 'chat_' + Date.now();
  document.getElementById('messages').innerHTML = '';
  renderWelcomeHero();
  marcarSessaoAtivaUI();
  fecharSidebarMobile();
}

function usarSugestao(txt) {
  document.getElementById('input').value = txt;
  enviar();
}

// Histórico Persistente
async function carregarHistoricoSessoes() {
  if (!authToken) return;
  try {
    const { r, d } = await fetchJsonSeguro('/api/chat/history', { headers: headersAuth() });
    if (!r.ok) return;
    sessoesCache = d.sessions || [];
    renderizarListaHistorico(sessoesCache);
  } catch (e) {}
}

function filtrarHistorico() {
  const q = (document.getElementById('historySearch').value || '').trim().toLowerCase();
  const filtrado = q ? sessoesCache.filter(s => (s.title || s.session_id).toLowerCase().includes(q)) : sessoesCache;
  renderizarListaHistorico(filtrado);
}

function renderizarListaHistorico(lista) {
  const box = document.getElementById('historyList');
  box.innerHTML = '';
  if (!lista.length) {
    box.innerHTML = '<div style="font-size:0.78rem;color:var(--muted);padding:6px">Nenhuma conversa encontrada.</div>';
    return;
  }
  for (const s of lista) {
    const item = document.createElement('div');
    item.className = 'hist-item' + (s.session_id === sessionId ? ' active' : '');
    item.dataset.sid = s.session_id;
    const title = document.createElement('span');
    title.className = 'hist-title';
    title.textContent = s.title || s.session_id;
    title.title = `${s.title || s.session_id} (${s.messages_count} msgs)`;
    title.onclick = () => abrirSessaoHistorico(s.session_id);
    const del = document.createElement('button');
    del.className = 'hist-del';
    del.textContent = '✕';
    del.title = 'Excluir conversa';
    del.onclick = (ev) => { ev.stopPropagation(); excluirSessaoHistorico(s.session_id); };
    item.appendChild(title);
    item.appendChild(del);
    box.appendChild(item);
  }
}

function marcarSessaoAtivaUI() {
  document.querySelectorAll('.hist-item').forEach(el => {
    el.classList.toggle('active', el.dataset.sid === sessionId);
  });
}

async function abrirSessaoHistorico(sid) {
  sessionId = sid;
  marcarSessaoAtivaUI();
  fecharSidebarMobile();
  const { r, d } = await fetchJsonSeguro('/api/chat/history?session_id=' + encodeURIComponent(sid), { headers: headersAuth() });
  if (!r.ok) return;
  const box = document.getElementById('messages');
  box.innerHTML = '';
  const msgs = d.messages || [];
  if (!msgs.length) { renderWelcomeHero(); return; }
  let lastQ = '';
  for (const m of msgs) {
    if (m.role === 'user') lastQ = m.content;
    addMsg(m.role === 'user' ? 'user' : 'assistant', m.content, m.role === 'user' ? 'Você' : `ONIX • ${m.backend || 'histórico'}`, lastQ);
  }
}

async function excluirSessaoHistorico(sid) {
  if (!confirm('Deseja excluir esta conversa do histórico?')) return;
  const { r } = await fetchJsonSeguro('/api/chat/history/delete', {
    method: 'POST',
    headers: headersAuth(),
    body: JSON.stringify({ session_id: sid })
  });
  if (r.ok) {
    if (sid === sessionId) novaConversa();
    carregarHistoricoSessoes();
  }
}

async function exportarConversaAtual() {
  try {
    const r = await fetch('/api/chat/history/export?session_id=' + encodeURIComponent(sessionId), { headers: headersAuth() });
    if (!r.ok) { alert('Envie ao menos uma mensagem nesta conversa antes de exportar.'); return; }
    const md = await r.text();
    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `onix_${sessionId}.md`;
    a.click();
    URL.revokeObjectURL(a.href);
  } catch (e) {
    alert('Não foi possível exportar a conversa.');
  }
}

// Anexo de Arquivo no Chat
function anexarArquivo(ev) {
  const f = ev.target.files && ev.target.files[0];
  if (!f) return;
  if (f.size > 61440) {
    alert('O arquivo deve ter no máximo 60 KB para análise direta no chat.');
    ev.target.value = '';
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    arquivoAnexado = { name: f.name, content: String(reader.result || '').slice(0, 12000) };
    renderAttachBar();
  };
  reader.readAsText(f);
  ev.target.value = '';
}

function removerAnexo() {
  arquivoAnexado = null;
  renderAttachBar();
}

function renderAttachBar() {
  const bar = document.getElementById('attachBar');
  if (!arquivoAnexado) {
    bar.innerHTML = '';
    bar.classList.add('hidden');
    return;
  }
  bar.classList.remove('hidden');
  bar.innerHTML = `<span class="attach-pill">📎 ${escapeHtml(arquivoAnexado.name)} (${arquivoAnexado.content.length} chars) <button onclick="removerAnexo()">✕</button></span>`;
}

async function atualizarStatus() {
  if (!authToken) return;
  try {
    const { r, d } = await fetchJsonSeguro('/api/status?session_id=' + encodeURIComponent(sessionId), { headers: headersAuth() });
    if (r.status === 401) { sair(); return; }
    const prov = d.llm_provider && d.llm_provider !== 'auto' ? d.llm_provider : (d.backend?.backend || 'local');
    document.getElementById('envStatus').textContent =
      `Motor: ${prov} • ${d.hardware?.compute_tier || 'local'} • ${d.skills_count || 0} skills`;

    const u = d.user || {tokens_used_today:0, daily_token_limit:2000};
    currentUser = Object.assign({}, currentUser || {}, u);
    const qPct = Math.min(100, Math.round((u.tokens_used_today / Math.max(1, u.daily_token_limit)) * 100));
    document.getElementById('quotaBox').innerHTML =
      `Usados hoje: <strong>${u.tokens_used_today}</strong> / ${u.daily_token_limit}<br/>` +
      `Restantes: <strong>${Math.max(0, u.daily_token_limit - u.tokens_used_today)}</strong> tokens` +
      `<div class="bar-bg"><div class="bar-fill" style="width:${Math.max(4, qPct)}%"></div></div>`;

    const ev = d.evolver || {};
    const enh = ev.enhancement || {level:1, title:'Aprendiz Local', xp:0, progress_pct:0};
    document.getElementById('evolverBox').innerHTML =
      `<strong>Nível ${enh.level}</strong> — ${escapeHtml(enh.title)}<br/>XP: <strong>${enh.xp}</strong> (${enh.progress_pct}%)` +
      `<div class="bar-bg"><div class="bar-fill" style="width:${Math.max(5, enh.progress_pct)}%"></div></div>`;

    if (d.mesh && d.mesh.self_cell) {
      document.getElementById('meshBox').innerHTML =
        `Célula: <strong>${escapeHtml(d.mesh.self_cell.hostname)}</strong> (score ${d.mesh.self_cell.score})<br/>` +
        `Conectadas: <strong>${d.mesh.peers_count}</strong>`;
    }
  } catch (e) {}
}

// Voz (TTS / STT / Biometria)
let jarvisVozAtiva = localStorage.getItem('onix_tts') === '1';
let jarvisEscutaAtiva = false;
let jarvisRec = null;

function atualizarBotaoVoz() {
  const b = document.getElementById('btnVoz');
  if (b) b.textContent = jarvisVozAtiva ? '🔊 Voz: ON' : '🔇 Voz: OFF';
}

function falarRespostaForcada(texto) {
  if (!('speechSynthesis' in window)) return;
  try {
    if (window.speechSynthesis.speaking) { window.speechSynthesis.cancel(); return; }
    const limpo = String(texto || '').replace(/```[\\s\\S]*?```/g, ' bloco de código ').replace(/[*#`_>]/g, '').slice(0, 600);
    const u = new SpeechSynthesisUtterance(limpo);
    u.lang = 'pt-BR';
    u.rate = 1.05;
    const vozes = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
    const vozPt = vozes.find(v => /pt[-_]BR/i.test(v.lang)) || vozes.find(v => /^pt/i.test(v.lang));
    if (vozPt) u.voice = vozPt;
    window.speechSynthesis.speak(u);
  } catch (e) {}
}

function falarResposta(texto) {
  if (!jarvisVozAtiva) return;
  if ('speechSynthesis' in window) { try { window.speechSynthesis.cancel(); } catch (e) {} }
  falarRespostaForcada(texto);
}

const modosOnixLista = [
  { label: 'Foco', cmd: 'foco' },
  { label: 'Dev Software', cmd: 'dev' },
  { label: 'Hacker Ético', cmd: 'hacker' },
  { label: 'Psico & Social', cmd: 'psico' },
  { label: 'QI & Lógica', cmd: 'qi' },
  { label: 'Engenharia', cmd: 'engenharia' },
  { label: 'Eco', cmd: 'eco' }
];
let idxModoOnix = 0;

function ciclarModoOnix() {
  idxModoOnix = (idxModoOnix + 1) % modosOnixLista.length;
  const item = modosOnixLista[idxModoOnix];
  const b = document.getElementById('btnModoWeb');
  if (b) b.textContent = '✦ Modo: ' + item.label;
  usarSugestao('modo ' + item.cmd);
}

function alternarVozJarvis() {
  jarvisVozAtiva = !jarvisVozAtiva;
  localStorage.setItem('onix_tts', jarvisVozAtiva ? '1' : '0');
  atualizarBotaoVoz();
  if (!jarvisVozAtiva && 'speechSynthesis' in window) window.speechSynthesis.cancel();
  if (jarvisVozAtiva) falarResposta('Modo de voz da ONIX ativado.');
}

function falarComMicrofone() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert('Reconhecimento de voz não suportado neste navegador (use Chrome ou Edge).'); return; }
  const rec = new SR();
  rec.lang = 'pt-BR';
  rec.interimResults = true;
  const btn = document.getElementById('btnMic');
  const inp = document.getElementById('input');
  if (btn) btn.textContent = '🔴';
  rec.onresult = (ev) => {
    let textoFinal = '';
    let textoParcial = '';
    for (let i = 0; i < ev.results.length; i++) {
      const t = String(ev.results[i][0].transcript || '');
      if (ev.results[i].isFinal) textoFinal += t + ' ';
      else textoParcial += t;
    }
    const exibido = (textoFinal + textoParcial).trim();
    if (inp && exibido) inp.value = exibido;
    if (textoFinal.trim()) {
      if (inp) inp.value = textoFinal.trim();
      enviar();
    }
  };
  rec.onend = () => { if (btn) btn.textContent = '🎙️'; };
  rec.onerror = () => { if (btn) btn.textContent = '🎙️'; };
  rec.start();
}

let incognitoAtivo = false;
function alternarIncognitoWeb() {
  incognitoAtivo = !incognitoAtivo;
  const b = document.getElementById('btnIncogWeb');
  if (b) {
    b.textContent = incognitoAtivo ? '🕶️ Incógnito: ON' : '🕶️ Incógnito: OFF';
    b.classList.toggle('active-chip', incognitoAtivo);
  }
  document.getElementById('incogBanner').classList.toggle('hidden', !incognitoAtivo);
}

function alternarEscutaJarvis() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert('Reconhecimento contínuo não suportado neste navegador (use Chrome ou Edge).'); return; }
  jarvisEscutaAtiva = !jarvisEscutaAtiva;
  const b = document.getElementById('btnEscuta');
  if (b) b.textContent = jarvisEscutaAtiva ? '👂 Escuta "ONIX": ON' : '👂 Escuta "ONIX": OFF';
  if (!jarvisEscutaAtiva) {
    if (jarvisRec) { try { jarvisRec.stop(); } catch (e) {} jarvisRec = null; }
    return;
  }
  jarvisRec = new SR();
  jarvisRec.lang = 'pt-BR';
  jarvisRec.continuous = true;
  jarvisRec.interimResults = false;
  jarvisRec.onresult = (ev) => {
    const res = ev.results[ev.results.length - 1];
    if (!res || !res.isFinal) return;
    const frase = String(res[0].transcript || '').trim();
    if (/\\b(onix|jarvis)\\b/i.test(frase)) {
      document.getElementById('input').value = frase;
      enviar();
    }
  };
  jarvisRec.onend = () => { if (jarvisEscutaAtiva && jarvisRec) { try { jarvisRec.start(); } catch (e) {} } };
  jarvisRec.start();
}

async function consultarPermissaoMicrofone() {
  if (!navigator.permissions || !navigator.permissions.query) return 'unknown';
  try { return (await navigator.permissions.query({ name: 'microphone' })).state; } catch (err) { return 'unknown'; }
}

function classificarErroMicrofone(err) {
  const nome = (err && err.name) ? String(err.name) : 'UnknownError';
  const msgOrig = (err && err.message) ? String(err.message) : String(err || '');
  if (!window.isSecureContext && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') {
    return { code: 'INSECURE_CONTEXT', userMessage: 'Microfone requer HTTPS ou http://127.0.0.1:8765.' };
  }
  if (nome === 'NotAllowedError' || nome === 'PermissionDeniedError' || nome === 'SecurityError') {
    return { code: 'PERMISSION_DENIED', userMessage: 'Permissão de microfone negada. Libere no ícone de cadeado do navegador.' };
  }
  if (nome === 'NotFoundError' || nome === 'DevicesNotFoundError') {
    return { code: 'NO_DEVICE', userMessage: 'Nenhum microfone detectado neste dispositivo.' };
  }
  return { code: nome, userMessage: `Falha na captura de áudio (${nome}): ${msgOrig || 'erro desconhecido'}.` };
}

async function capturarAssinaturaVocal(duracaoMs = 2800, onStage = null) {
  const report = (fase) => { if (typeof onStage === 'function') onStage(fase); };
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    const e = new Error('API MediaDevices indisponível.'); e.name = 'NotSupportedError'; throw e;
  }
  const permState = await consultarPermissaoMicrofone();
  if (permState === 'denied') { const e = new Error('Microfone bloqueado.'); e.name = 'NotAllowedError'; throw e; }
  report('Gravando...');
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  const ctx = new AudioCtx();
  try {
    if (ctx.state === 'suspended') await ctx.resume();
    const src = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;
    src.connect(analyser);
    const bins = new Float32Array(analyser.frequencyBinCount);
    const acum = new Array(32).fill(0);
    let quadros = 0;
    const passo = Math.max(1, Math.floor(bins.length / 32));
    const inicio = Date.now();
    while (Date.now() - inicio < duracaoMs) {
      analyser.getFloatFrequencyData(bins);
      for (let b = 0; b < 32; b++) {
        let soma = 0;
        for (let k = 0; k < passo; k++) {
          const db = bins[b * passo + k];
          soma += Number.isFinite(db) ? Math.max(0, db + 110) : 0;
        }
        acum[b] += soma / passo;
      }
      quadros++;
      await new Promise(r => setTimeout(r, 80));
    }
    return acum.map(v => Number((v / Math.max(1, quadros)).toFixed(4)));
  } finally {
    stream.getTracks().forEach(t => t.stop());
    try { await ctx.close(); } catch (e) {}
  }
}

async function cadastrarMinhaVoz() {
  const btn = document.getElementById('btnCadVoz');
  const setStatus = (txt) => { if (btn) btn.textContent = txt; };
  try {
    setStatus('🟡 Preparando...');
    addMsg('assistant', 'Preparando captura de voz (3s). Fale: **"Onix, ativar sistema de voz"**.', 'Biometria Vocal');
    let resObj = null;
    try {
      const features = await capturarAssinaturaVocal(3000, (f) => setStatus('🔴 ' + f));
      resObj = await fetchJsonSeguro('/api/voice/enroll', {
        method: 'POST', headers: headersAuth(), body: JSON.stringify({ features, passphrase: 'Onix ativar sistema de voz' })
      });
    } catch (errMic) {
      const diag = classificarErroMicrofone(errMic);
      if ((location.hostname === '127.0.0.1' || location.hostname === 'localhost') && diag.code === 'PERMISSION_DENIED') {
        resObj = await fetchJsonSeguro('/api/voice/enroll-local', {
          method: 'POST', headers: headersAuth(), body: JSON.stringify({ passphrase: 'Onix ativar sistema de voz' })
        });
      } else { addMsg('assistant', diag.userMessage, 'Biometria Vocal'); return; }
    }
    const msg = resObj.r.ok ? `Voz cadastrada com sucesso para **${resObj.d.username}** (${resObj.d.samples_count} amostra(s)).` : (resObj.d.error || 'Falha ao cadastrar voz.');
    addMsg('assistant', msg, 'Biometria Vocal');
    falarResposta(msg);
  } finally {
    setStatus('🧬 Cadastrar Voz');
  }
}

async function verificarMinhaVoz() {
  const btn = document.getElementById('btnVerVoz');
  const setStatus = (txt) => { if (btn) btn.textContent = txt; };
  try {
    setStatus('🟡 Preparando...');
    addMsg('assistant', 'Fale sua frase de verificação por 2,5 segundos...', 'Biometria Vocal');
    let resObj = null;
    try {
      const features = await capturarAssinaturaVocal(2500, (f) => setStatus('🔴 ' + f));
      resObj = await fetchJsonSeguro('/api/voice/verify', { method: 'POST', headers: headersAuth(), body: JSON.stringify({ features }) });
    } catch (errMic) {
      const diag = classificarErroMicrofone(errMic);
      if ((location.hostname === '127.0.0.1' || location.hostname === 'localhost') && diag.code === 'PERMISSION_DENIED') {
        resObj = await fetchJsonSeguro('/api/voice/verify-local', { method: 'POST', headers: headersAuth(), body: JSON.stringify({}) });
      } else { addMsg('assistant', diag.userMessage, 'Biometria Vocal'); return; }
    }
    const msg = resObj.d.message || resObj.d.reason || resObj.d.error || 'Verificação concluída.';
    addMsg('assistant', msg, resObj.d.matched ? 'Biometria • CONFIRMADA' : 'Biometria • NÃO RECONHECIDA');
    falarResposta(msg);
  } finally {
    setStatus('🔍 Verificar Voz');
  }
}

// Envio de mensagem no Chat
async function enviar() {
  if (enviandoAgora) return;
  const inp = document.getElementById('input');
  let text = inp.value.trim();
  if (!text && !arquivoAnexado) return;

  let displayMsg = text || `Analise o arquivo anexado: ${arquivoAnexado.name}`;
  let payloadText = text || `Resuma e analise o arquivo anexado '${arquivoAnexado.name}':`;
  if (arquivoAnexado) {
    displayMsg = (text ? text + '\\n' : '') + `📎 [Arquivo: ${arquivoAnexado.name}]`;
    payloadText = `${payloadText}\\n\\n--- Arquivo: ${arquivoAnexado.name} ---\\n${arquivoAnexado.content}`;
    removerAnexo();
  }

  ultimaPerguntaUsuario = payloadText;
  inp.value = '';
  inp.style.height = 'auto';
  addMsg('user', displayMsg, 'Você');

  enviandoAgora = true;
  document.getElementById('btnSend').disabled = true;
  const thinking = addMsg('assistant', '', 'ONIX • Pensando...', payloadText);
  thinking.body.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';

  try {
    const { r, d } = await fetchJsonSeguro('/api/chat', {
      method: 'POST',
      headers: headersAuth(),
      body: JSON.stringify({ text: payloadText, session_id: sessionId, incognito: incognitoAtivo })
    });
    if (r.status === 401) { sair(); return; }
    const reply = d.reply || d.error || 'Não consegui gerar uma resposta agora. Tente novamente.';
    thinking.el.dataset.rawText = reply;
    thinking.body.innerHTML = renderMarkdownSeguro(reply);
    const ms = d.latency_ms ? ` • ${Math.round(d.latency_ms)}ms` : '';
    const eng = d.model || d.backend || 'ONIX';
    const incTag = d.incognito ? ' • Incógnito' : '';
    thinking.metaSpan.textContent = `ONIX (${eng}${ms}${incTag})`;
    falarResposta(reply);
    atualizarStatus();
    if (!incognitoAtivo) carregarHistoricoSessoes();
  } catch (err) {
    const msgErr = 'Falha de comunicação com o servidor ONIX. Verifique se o serviço está ativo e tente novamente.';
    thinking.el.dataset.rawText = msgErr;
    thinking.body.innerHTML = renderMarkdownSeguro(msgErr);
    thinking.metaSpan.textContent = 'ONIX • Erro de conexão';
  } finally {
    enviandoAgora = false;
    document.getElementById('btnSend').disabled = false;
    document.getElementById('messages').scrollTop = document.getElementById('messages').scrollHeight;
  }
}

// Conta & Senha
function abrirModalConta() {
  const u = currentUser || {};
  document.getElementById('accountInfo').innerHTML =
    `Usuário: <strong>${escapeHtml(u.username || '-')}</strong><br/>` +
    `E-mail: <strong>${escapeHtml(u.email || 'não cadastrado')}</strong><br/>` +
    `Perfil: <strong>${escapeHtml(u.role || 'user')}</strong> • Cota diária: <strong>${Number(u.daily_token_limit || 0)}</strong> tokens`;
  document.getElementById('oldPwd').value = '';
  document.getElementById('newPwd').value = '';
  document.getElementById('pwdStatus').textContent = '';
  document.getElementById('accountModal').classList.remove('hidden');
}
function fecharModalConta() { document.getElementById('accountModal').classList.add('hidden'); }

async function alterarMinhaSenha() {
  const current_password = document.getElementById('oldPwd').value;
  const new_password = document.getElementById('newPwd').value;
  const st = document.getElementById('pwdStatus');
  st.textContent = 'Salvando...';
  const { r, d } = await fetchJsonSeguro('/api/auth/change-password', {
    method: 'POST', headers: headersAuth(), body: JSON.stringify({ current_password, new_password })
  });
  st.style.color = r.ok ? 'var(--green)' : 'var(--danger)';
  st.textContent = d.message || d.error || (r.ok ? 'Senha alterada com sucesso.' : 'Erro ao alterar senha.');
  if (r.ok) { document.getElementById('oldPwd').value = ''; document.getElementById('newPwd').value = ''; }
}

// Painel Admin: Motor LLM
async function carregarConfigLLM() {
  const { r, d } = await fetchJsonSeguro('/api/admin/llm', { headers: headersAuth() });
  if (!r.ok) return;
  llmProvidersCatalog = d.providers || {};
  const sel = document.getElementById('llmProvider');
  sel.innerHTML = '';
  for (const [k, meta] of Object.entries(llmProvidersCatalog)) {
    const opt = document.createElement('option');
    opt.value = k;
    opt.textContent = meta.label || k;
    sel.appendChild(opt);
  }
  sel.value = d.provider || 'auto';
  document.getElementById('llmModel').value = d.model || '';
  document.getElementById('llmBaseUrl').value = d.base_url || '';
  document.getElementById('llmApiKey').value = '';
  document.getElementById('llmApiKey').placeholder = d.has_api_key ? `Chave salva (${d.api_key_masked})` : 'Cole sua chave API (opcional)';
  document.getElementById('llmTemp').value = d.temperature ?? 0.35;
  document.getElementById('llmMaxTok').value = d.max_tokens ?? 900;
  document.getElementById('llmWebFb').checked = d.web_fallback !== false;
  const ollamaInfo = (d.ollama_models && d.ollama_models.length) ? `Ollama modelos: ${d.ollama_models.join(', ')}` : 'Ollama local não detectado no momento.';
  document.getElementById('llmStatusMsg').textContent = ollamaInfo;
}

function aoTrocarProvedorLLM() {
  const k = document.getElementById('llmProvider').value;
  const meta = llmProvidersCatalog[k] || {};
  if (meta.default_model) document.getElementById('llmModel').placeholder = `Padrão: ${meta.default_model}`;
  if (meta.default_base_url) document.getElementById('llmBaseUrl').placeholder = `Padrão: ${meta.default_base_url}`;
}

async function salvarConfigLLM() {
  const st = document.getElementById('llmStatusMsg');
  st.textContent = 'Salvando configuração...';
  const payload = {
    provider: document.getElementById('llmProvider').value,
    model: document.getElementById('llmModel').value.trim(),
    base_url: document.getElementById('llmBaseUrl').value.trim(),
    temperature: parseFloat(document.getElementById('llmTemp').value || '0.35'),
    max_tokens: parseInt(document.getElementById('llmMaxTok').value || '900', 10),
    web_fallback: document.getElementById('llmWebFb').checked
  };
  const keyVal = document.getElementById('llmApiKey').value.trim();
  if (keyVal) payload.api_key = keyVal;
  const { r, d } = await fetchJsonSeguro('/api/admin/llm', {
    method: 'POST', headers: headersAuth(), body: JSON.stringify(payload)
  });
  st.style.color = r.ok ? 'var(--green)' : 'var(--danger)';
  st.textContent = r.ok ? `Configuração salva! Provedor ativo: ${d.provider}.` : (d.error || 'Erro ao salvar.');
  if (r.ok) { carregarConfigLLM(); atualizarStatus(); }
}

async function testarConfigLLM() {
  const st = document.getElementById('llmStatusMsg');
  st.style.color = 'var(--muted)';
  st.textContent = 'Testando conexão com o motor de IA...';
  const { r, d } = await fetchJsonSeguro('/api/admin/llm/test', { method: 'POST', headers: headersAuth() });
  st.style.color = d.ok ? 'var(--green)' : 'var(--danger)';
  st.textContent = d.message || d.error || (r.ok ? 'OK' : 'Falha');
}

async function carregarDiagnostico() {
  document.getElementById('adminOut').textContent = 'Coletando diagnóstico do sistema...';
  const { d } = await fetchJsonSeguro('/api/admin/diagnostics', { headers: headersAuth() });
  document.getElementById('adminOut').textContent = JSON.stringify(d, null, 2);
}

async function acaoAdmin(rota, aviso) {
  document.getElementById('adminOut').textContent = aviso;
  const { d } = await fetchJsonSeguro(rota, { method: 'POST', headers: headersAuth() });
  document.getElementById('adminOut').textContent = d.report || d.message || d.error || JSON.stringify(d, null, 2);
  atualizarStatus();
}

async function conectarCelula() {
  const url = document.getElementById('peerUrl').value.trim();
  if (!url) return;
  const { d } = await fetchJsonSeguro('/api/mesh/peers', { method: 'POST', headers: headersAuth(), body: JSON.stringify({url}) });
  document.getElementById('adminOut').textContent = d.message || d.error;
  document.getElementById('peerUrl').value = '';
  atualizarStatus();
}

async function carregarUsuarios() {
  const { r, d } = await fetchJsonSeguro('/api/admin/users', { headers: headersAuth() });
  if (!r.ok) return;
  const tb = document.getElementById('usersTable');
  tb.innerHTML = '';
  for (const u of (d.users || [])) {
    const tr = document.createElement('tr');
    const uname = escapeHtml(u.username);
    const urole = escapeHtml(u.role);
    const protegido = u.username === 'orlokfalcom' || (currentUser && u.username === currentUser.username);
    const quotaBtn = `<button class="btn ghost small" onclick="ajustarCotaUsuario('${uname}', ${Number(u.daily_token_limit)||2000})">Cota</button>`;
    const toggleBtn = protegido ? '' :
      ` <button class="btn ghost small" onclick="alternarUsuario('${uname}', ${!u.active})">${u.active ? 'Bloquear' : 'Ativar'}</button>`;
    tr.innerHTML = `<td><strong>${uname}</strong></td><td>${urole}</td><td>${Number(u.tokens_used_today) || 0} / ${Number(u.daily_token_limit) || 0}</td><td>${u.active ? 'Ativo' : 'Bloqueado'}</td><td>${quotaBtn}${toggleBtn}</td>`;
    tb.appendChild(tr);
  }
}

async function ajustarCotaUsuario(username, atual) {
  const novo = prompt(`Nova cota diária de tokens para '${username}':`, String(atual));
  if (novo === null) return;
  const val = parseInt(novo, 10);
  if (!Number.isFinite(val) || val < 100) { alert('Informe um número maior ou igual a 100.'); return; }
  const { d } = await fetchJsonSeguro('/api/admin/users/quota', {
    method: 'POST', headers: headersAuth(), body: JSON.stringify({ username, daily_token_limit: val })
  });
  document.getElementById('adminOut').textContent = d.message || d.error;
  carregarUsuarios();
  atualizarStatus();
}

async function criarUsuario() {
  const username = document.getElementById('newU').value.trim();
  const password = document.getElementById('newP').value;
  const role = document.getElementById('newR').value;
  const daily_token_limit = parseInt(document.getElementById('newL').value || '2000', 10);
  const { r, d } = await fetchJsonSeguro('/api/admin/users', {
    method: 'POST', headers: headersAuth(), body: JSON.stringify({username, password, role, daily_token_limit})
  });
  document.getElementById('adminOut').textContent = d.message || d.error;
  if (r.ok) { document.getElementById('newU').value = ''; document.getElementById('newP').value = ''; carregarUsuarios(); }
}

async function alternarUsuario(username, active) {
  const { d } = await fetchJsonSeguro('/api/admin/users/toggle', {
    method: 'POST', headers: headersAuth(), body: JSON.stringify({username, active})
  });
  document.getElementById('adminOut').textContent = d.message || d.error;
  carregarUsuarios();
}

// Auto-resize textarea + atalhos
const inpEl = document.getElementById('input');
inpEl.addEventListener('input', () => {
  inpEl.style.height = 'auto';
  inpEl.style.height = Math.min(150, inpEl.scrollHeight) + 'px';
});
inpEl.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); enviar(); }
});
document.getElementById('loginPass').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') fazerLogin();
});

// Auto-login com sessão persistente
(async () => {
  const qs = new URLSearchParams(window.location.search);
  const urlTok = qs.get('token');
  if (urlTok) {
    authToken = urlTok;
    localStorage.setItem('onix_token', authToken);
    qs.delete('token');
    const novaQs = qs.toString();
    try { history.replaceState(null, '', window.location.pathname + (novaQs ? '?' + novaQs : '')); } catch (e) {}
  }
  if (!authToken) return;
  try {
    const { r, d } = await fetchJsonSeguro('/api/auth/me', { headers: headersAuth() });
    if (r.ok) iniciarSessaoUI(d);
    else sair();
  } catch (e) {}
})();
</script>
</body>
</html>
"""


def _chamar_on_chat(
    on_chat: Callable[..., dict[str, Any]],
    texto: str,
    sid: str,
    usr: Optional[dict[str, Any]],
    incognito: bool,
) -> dict[str, Any]:
    """Invoca callback on_chat mantendo compatibilidade com callbacks de 3 ou 4 argumentos."""
    try:
        sig = inspect.signature(on_chat)
        if "incognito" in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ):
            return on_chat(texto, sid, usr, incognito=incognito)
    except (TypeError, ValueError):
        pass
    return on_chat(texto, sid, usr)


def criar_servidor(
    host: str,
    port: int,
    on_status: Callable[[str, Optional[dict[str, Any]]], dict[str, Any]],
    on_ask: Callable[[str], dict[str, Any]],
    on_queue: Callable[[str], str],
    on_train: Callable[[], str],
    on_chat: Optional[Callable[..., dict[str, Any]]] = None,
    on_forge: Optional[Callable[[], str]] = None,
    on_shield: Optional[Callable[[], str]] = None,
    on_radar: Optional[Callable[[], str]] = None,
    on_mesh_add_peer: Optional[Callable[[str], str]] = None,
    on_mesh_execute: Optional[Callable[[str], dict[str, Any]]] = None,
    rate_limiter: Optional[Any] = None,
    auth_mgr: Optional[Any] = None,
    vpn_guard: Optional[Any] = None,
    history_mgr: Optional[Any] = None,
) -> ThreadingHTTPServer:
    """Cria servidor HTTP de produção com interface moderna, RBAC persistente, LLM dinâmico e escudo WAF/VPN."""

    if vpn_guard is None:
        try:
            from skills.cyber_shield import VpnTorGuard
            vpn_guard = VpnTorGuard()
        except Exception:
            vpn_guard = None

    try:
        try:
            from skills.voice_biometrics import VoiceBiometrics
        except ImportError:
            from voice_biometrics import VoiceBiometrics  # type: ignore[import-not-found]
        voice_mgr: Optional[Any] = VoiceBiometrics()
    except Exception:
        voice_mgr = None

    try:
        try:
            from skills.cyber_shield import inspecionar_texto_ameacas as _scan_threats
        except ImportError:
            from cyber_shield import inspecionar_texto_ameacas as _scan_threats  # type: ignore[import-not-found]
    except Exception:
        _scan_threats = None

    class OnixHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            del format, args
            return

        def _client_ip(self) -> str:
            xff = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            return xff or (self.client_address[0] if self.client_address else "127.0.0.1")

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            req_id = (self.headers.get("X-Request-ID", "") or "").strip()[:64] or f"onix-{int(time.time()*1000)}"
            self.send_header("X-Request-ID", req_id)
            self.send_header("X-XSS-Protection", "1; mode=block")
            self.send_header("Permissions-Policy", "geolocation=(), microphone=(self), camera=()")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'",
            )

        def _send_cors_headers(self) -> None:
            origin = self.headers.get("Origin", "").strip()
            if origin and (origin.startswith("http://127.0.0.1") or origin.startswith("http://localhost")):
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Credentials", "true")
                self.send_header("Vary", "Origin")
            else:
                self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Onix-Token, X-Onix-Mesh-Token")
            self._send_security_headers()

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._send_cors_headers()
            self.end_headers()

        def _safe_write(self, body: bytes) -> None:
            try:
                self.wfile.write(body)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError, OSError):
                pass

        def _send_json(self, payload: dict[str, Any], code: int = 200, set_cookie: Optional[str] = None) -> None:
            with _METRICS_LOCK:
                _HTTP_METRICS["requests_total"] += 1
                if 200 <= code < 300:
                    _HTTP_METRICS["status_2xx"] += 1
                elif 400 <= code < 500:
                    _HTTP_METRICS["status_4xx"] += 1
                    if code == 403 and payload.get("code") in {"waf_blocked", "protocol_blocked"}:
                        _HTTP_METRICS["waf_blocks_total"] += 1
                elif code >= 500:
                    _HTTP_METRICS["status_5xx"] += 1
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self._send_cors_headers()
            if set_cookie:
                self.send_header("Set-Cookie", set_cookie)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)

        def _send_text(self, texto: str, content_type: str = "text/plain; charset=utf-8", code: int = 200) -> None:
            body = texto.encode("utf-8")
            self.send_response(code)
            self._send_security_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)

        def _send_block_html(self, mensagem: str) -> None:
            html_out = (
                "<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'/>"
                "<title>ONIX — Acesso Bloqueado</title>"
                "<style>body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;"
                "background:#0a0d14;color:#eef2f7;font-family:system-ui,sans-serif;padding:20px;}"
                ".box{max-width:520px;background:#121722;border:1px solid #ef4444;border-radius:14px;padding:28px;}"
                "h1{margin:0 0 10px;color:#f87171;font-size:1.35rem;}p{color:#cbd5e1;line-height:1.55;}</style>"
                f"</head><body><div class='box'><h1>Acesso Bloqueado (Anti-VPN / Anti-Tor)</h1><p>{_html.escape(mensagem)}</p>"
                "<p style='font-size:0.85rem;color:#94a3b8;'>A ONIX exige conexão direta e verificada para "
                "proteção da rede P2P e integridade dos usuários.</p></div></body></html>"
            ).encode("utf-8")
            self.send_response(403)
            self._send_security_headers()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_out)))
            self.end_headers()
            self._safe_write(html_out)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(min(length, 262144)).decode("utf-8", errors="replace") if length > 0 else "{}"
            try:
                data = json.loads(raw)
                if not isinstance(data, dict):
                    return {}
                try:
                    try:
                        from skills.autonomous_cyber_defense import validar_profundidade_json
                    except ImportError:
                        from autonomous_cyber_defense import validar_profundidade_json  # type: ignore[import-not-found]
                    if not validar_profundidade_json(data, max_depth=24):
                        return {"__onix_json_bomb__": True}
                except Exception:
                    pass
                return data
            except ValueError:
                return {}

        def _registrar_ips_como_celulas(self) -> list[str]:
            if on_mesh_add_peer is None:
                return []
            candidatos: list[str] = []
            xff = self.headers.get("X-Forwarded-For", "")
            if xff:
                for parte in xff.split(","):
                    ip_p = parte.strip()
                    if ip_p and ip_p not in candidatos:
                        candidatos.append(ip_p)
            remoto = self.client_address[0] if self.client_address else ""
            if remoto and remoto not in candidatos:
                candidatos.append(remoto)

            registrados: list[str] = []
            for ip_c in candidatos:
                try:
                    on_mesh_add_peer(f"http://{ip_c}:{port}")
                    registrados.append(ip_c)
                except Exception:
                    pass
            return registrados

        def _checar_acesso_rede(self, resposta_json: bool = True) -> bool:
            self._registrar_ips_como_celulas()
            ip = self._client_ip()
            if rate_limiter is not None and hasattr(rate_limiter, "esta_banido") and rate_limiter.esta_banido(ip):
                msg = "Seu IP foi temporariamente bloqueado pelas contramedidas da ONIX (IP Jail)."
                if resposta_json:
                    self._send_json({"error": msg, "code": "ip_banned"}, code=403)
                else:
                    self._send_block_html(msg)
                return False

            if vpn_guard is not None:
                res = vpn_guard.verificar_conexao(ip, dict(self.headers.items()))
                if not res.get("allowed", True):
                    if rate_limiter is not None and hasattr(rate_limiter, "registrar_infracao"):
                        rate_limiter.registrar_infracao(ip, motivo=f"vpn_tor:{res.get('category', 'VPN')}", peso=1)
                    msg = str(res.get("message", "Acesso via VPN ou Tor bloqueado."))
                    if resposta_json:
                        self._send_json({"error": msg, "code": "vpn_tor_blocked", "category": res.get("category")}, code=403)
                    else:
                        self._send_block_html(msg)
                    return False
            return True

        def _checar_limite(self) -> bool:
            if rate_limiter is None:
                return True
            ip = self._client_ip()
            if not rate_limiter.permitir(ip):
                self._send_json({"error": "Limite de requisições excedido (proteção DoS/IP Jail ativa)."}, code=429)
                return False
            return True

        def _checar_payload_waf(self, conteudo: str, apenas_criticos: bool = False) -> bool:
            if _scan_threats is None or not conteudo:
                return True
            achados = _scan_threats(conteudo, origem="http_payload")
            niveis = {"CRITICAL"} if apenas_criticos else {"CRITICAL", "HIGH"}
            graves = [a for a in achados if a.get("severity") in niveis]
            if graves:
                ip = self._client_ip()
                if rate_limiter is not None and hasattr(rate_limiter, "registrar_infracao"):
                    rate_limiter.registrar_infracao(ip, motivo=f"waf:{graves[0]['threat']}", peso=2)
                self._send_json(
                    {"error": f"Requisição bloqueada pelo Escudo Cibernético ({graves[0]['threat']}).", "code": "waf_blocked"},
                    code=403,
                )
                return False
            return True

        def _extrair_token_cookie(self) -> str:
            raw_cookie = self.headers.get("Cookie", "")
            for parte in raw_cookie.split(";"):
                if "=" in parte:
                    k, v = parte.split("=", 1)
                    if k.strip() == "onix_session":
                        return v.strip()
            return ""

        def _usuario_atual(self) -> Optional[dict[str, Any]]:
            if auth_mgr is None:
                return {"username": "admin", "role": "admin", "daily_token_limit": 100000, "tokens_used_today": 0}
            token = self.headers.get("X-Onix-Token", "").strip() or self._extrair_token_cookie()
            return auth_mgr.validar_token(token) if token else None

        def _exigir_auth(self, somente_admin: bool = False) -> Optional[dict[str, Any]]:
            usr = self._usuario_atual()
            if usr is None:
                self._send_json({"error": "Faça login para continuar."}, code=401)
                return None
            if somente_admin and usr.get("role") != "admin":
                self._send_json({"error": "Acesso restrito: este recurso exige perfil Administrador."}, code=403)
                return None
            return usr

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            rota = parsed.path

            if rota == "/api/live":
                self._send_json({"alive": True, "service": "ONIX", "version": "7.0.0"})
                return

            if rota in {"/favicon.ico", "/onix-icon.svg", "/onix-icon.png"}:
                assets_dir = Path(__file__).resolve().parent.parent / "assets"
                asset_map = {
                    "/favicon.ico": (assets_dir / "onix_icon.ico", "image/x-icon"),
                    "/onix-icon.svg": (assets_dir / "onix_icon.svg", "image/svg+xml; charset=utf-8"),
                    "/onix-icon.png": (assets_dir / "onix_icon.png", "image/png"),
                }
                fpath, ctype = asset_map[rota]
                if fpath.is_file():
                    raw = fpath.read_bytes()
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self._safe_write(raw)
                else:
                    self._send_json({"error": "Ícone não encontrado."}, code=404)
                return

            if rota == "/api/ready":
                mem_dir = Path(__file__).resolve().parent.parent / "memory"
                ready_ok = mem_dir.is_dir()
                self._send_json(
                    {
                        "ready": ready_ok,
                        "service": "ONIX",
                        "version": "7.0.0",
                        "uptime_s": round(time.monotonic() - _SERVER_STARTED_AT, 1),
                    },
                    code=200 if ready_ok else 503,
                )
                return

            if rota == "/metrics":
                uptime_s = round(time.monotonic() - _SERVER_STARTED_AT, 2)
                ckpts_total = 0
                mems_total = 0
                try:
                    try:
                        from skills.persistent_checkpoint_store import PersistentNeuralStore
                    except ImportError:
                        from persistent_checkpoint_store import PersistentNeuralStore  # type: ignore[import-not-found]
                    ps = PersistentNeuralStore().resumo_persistencia()
                    ckpts_total = int(ps.get("checkpoints_total", 0))
                    mems_total = int(ps.get("long_term_memories_total", 0))
                except Exception:
                    pass
                with _METRICS_LOCK:
                    req_tot = _HTTP_METRICS["requests_total"]
                    s2 = _HTTP_METRICS["status_2xx"]
                    s4 = _HTTP_METRICS["status_4xx"]
                    s5 = _HTTP_METRICS["status_5xx"]
                    waf_b = _HTTP_METRICS["waf_blocks_total"]
                lines = [
                    "# HELP onix_up ONIX 6.0 service availability (1=up).",
                    "# TYPE onix_up gauge",
                    "onix_up 1",
                    "# HELP onix_uptime_seconds Process uptime in seconds.",
                    "# TYPE onix_uptime_seconds gauge",
                    f"onix_uptime_seconds {uptime_s}",
                    "# HELP onix_http_requests_total Total JSON HTTP responses served.",
                    "# TYPE onix_http_requests_total counter",
                    f"onix_http_requests_total {req_tot}",
                    f'onix_http_responses_total{{class="2xx"}} {s2}',
                    f'onix_http_responses_total{{class="4xx"}} {s4}',
                    f'onix_http_responses_total{{class="5xx"}} {s5}',
                    "# HELP onix_waf_blocks_total Total requests blocked by WAF/protocol guards.",
                    "# TYPE onix_waf_blocks_total counter",
                    f"onix_waf_blocks_total {waf_b}",
                    "# HELP onix_sqlite_checkpoints_total Persisted neural checkpoints.",
                    "# TYPE onix_sqlite_checkpoints_total gauge",
                    f"onix_sqlite_checkpoints_total {ckpts_total}",
                    "# HELP onix_sqlite_memories_total Persisted long-term memories.",
                    "# TYPE onix_sqlite_memories_total gauge",
                    f"onix_sqlite_memories_total {mems_total}",
                ]
                self._send_text("\n".join(lines) + "\n", content_type="text/plain; version=0.0.4; charset=utf-8", code=200)
                return

            if rota == "/api/health":
                self._send_json(
                    {
                        "status": "ok",
                        "service": "ONIX",
                        "version": "7.0.0",
                        "uptime_s": round(time.monotonic() - _SERVER_STARTED_AT, 1),
                    }
                )
                return

            if rota == "/v7":
                try:
                    try:
                        from skills.onix_v7_cognitive_stream_engine import gerar_html_v7_studio
                    except ImportError:
                        from onix_v7_cognitive_stream_engine import gerar_html_v7_studio  # type: ignore[import-not-found]
                    body_v7 = gerar_html_v7_studio().encode("utf-8")
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body_v7)))
                    self.end_headers()
                    self._safe_write(body_v7)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/v7/ledger/verify":
                try:
                    try:
                        from skills.onix_v7_cognitive_stream_engine import CryptographicProofLedger
                    except ImportError:
                        from onix_v7_cognitive_stream_engine import CryptographicProofLedger  # type: ignore[import-not-found]
                    self._send_json(CryptographicProofLedger().verificar_cadeia_provas())
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, code=500)
                return

            if rota == "/api/v1/v7/ledger/recent":
                try:
                    try:
                        from skills.onix_v7_cognitive_stream_engine import CryptographicProofLedger
                    except ImportError:
                        from onix_v7_cognitive_stream_engine import CryptographicProofLedger  # type: ignore[import-not-found]
                    self._send_json({"ok": True, "receipts": CryptographicProofLedger().listar_recibos_recentes(limite=15)})
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, code=500)
                return

            if not self._checar_acesso_rede(resposta_json=(rota != "/")):
                return

            if rota == "/":
                body = HTML_PAGE.encode("utf-8")
                self.send_response(200)
                self._send_security_headers()
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self._safe_write(body)
                return

            if rota == "/.well-known/agent.json":
                try:
                    try:
                        from skills.a2a_agent_protocol import gerar_agent_card
                    except ImportError:
                        from a2a_agent_protocol import gerar_agent_card  # type: ignore[import-not-found]
                    self._send_json(gerar_agent_card(f"http://{host}:{port}"))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/manifest.json":
                manifest = {
                    "name": "ONIX v6.0 — Assistente de IA",
                    "short_name": "ONIX",
                    "start_url": "/",
                    "display": "standalone",
                    "background_color": "#090d16",
                    "theme_color": "#06b6d4",
                    "icons": [
                        {"src": "/onix-icon.png", "sizes": "512x512", "type": "image/png"},
                        {"src": "/onix-icon.svg", "sizes": "any", "type": "image/svg+xml"},
                    ],
                }
                self._send_json(manifest)
                return

            if rota == "/api/skills/manifest":
                try:
                    try:
                        from skills.skill_sync_mesh import gerar_manifesto_skills
                    except ImportError:
                        from skill_sync_mesh import gerar_manifesto_skills  # type: ignore[import-not-found]
                    self._send_json(gerar_manifesto_skills(assinar=True))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/auto-train/history":
                try:
                    try:
                        from skills.auto_training_orchestrator_v6 import AutoTrainingRunStore
                    except ImportError:
                        from auto_training_orchestrator_v6 import AutoTrainingRunStore  # type: ignore[import-not-found]
                    self._send_json({"ok": True, "runs": AutoTrainingRunStore().listar_historico(limite=20)})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/knowledge/topics":
                try:
                    try:
                        from skills.online_autonomous_research_engine import AutonomousKnowledgeHub
                    except ImportError:
                        from online_autonomous_research_engine import AutonomousKnowledgeHub  # type: ignore[import-not-found]
                    self._send_json({"ok": True, "topics": AutonomousKnowledgeHub().listar_topicos(limite=50)})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/knowledge/audit":
                try:
                    try:
                        from skills.knowledge_refinement_engine import auditar_conhecimento_armazenado
                    except ImportError:
                        from knowledge_refinement_engine import auditar_conhecimento_armazenado  # type: ignore[import-not-found]
                    self._send_json(auditar_conhecimento_armazenado())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/models/catalog":
                try:
                    try:
                        from skills.hybrid_model_orchestrator import descobrir_todos_modelos
                    except ImportError:
                        from hybrid_model_orchestrator import descobrir_todos_modelos  # type: ignore[import-not-found]
                    self._send_json(descobrir_todos_modelos())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/projects/list":
                try:
                    try:
                        from skills.universal_project_generator import listar_projetos_gerados
                    except ImportError:
                        from universal_project_generator import listar_projetos_gerados  # type: ignore[import-not-found]
                    self._send_json({"ok": True, "projects": listar_projetos_gerados()})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/dev-engine/status":
                try:
                    from dev_engine import OnixDevOrchestrator  # type: ignore[import-not-found]
                    self._send_json(OnixDevOrchestrator().status())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/dev-engine/projects":
                try:
                    from dev_engine import OnixDevOrchestrator  # type: ignore[import-not-found]
                    self._send_json({"ok": True, "projects": OnixDevOrchestrator().memory.listar_projetos(limite=50)})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/ute/capability-center":
                try:
                    from ute import gerar_relatorio_capability_center  # type: ignore[import-not-found]
                    self._send_json(gerar_relatorio_capability_center())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/ute/capability-center":
                try:
                    from ute import gerar_html_capability_center  # type: ignore[import-not-found]
                    body = gerar_html_capability_center().encode("utf-8")
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self._safe_write(body)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/educa/status":
                try:
                    from educa import OnixEducaOrchestrator  # type: ignore[import-not-found]
                    self._send_json(OnixEducaOrchestrator().status())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/educa":
                try:
                    from educa import gerar_html_educa_studio  # type: ignore[import-not-found]
                    body = gerar_html_educa_studio().encode("utf-8")
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self._safe_write(body)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/creative/capability-center":
                try:
                    from creative import gerar_creation_capability_center  # type: ignore[import-not-found]
                    self._send_json(gerar_creation_capability_center())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/creative":
                try:
                    from creative import gerar_html_creative_studio  # type: ignore[import-not-found]
                    body = gerar_html_creative_studio().encode("utf-8")
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self._safe_write(body)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/neural/map":
                try:
                    try:
                        from skills.neural_map_visualizer import gerar_dados_mapa_neural
                    except ImportError:
                        from neural_map_visualizer import gerar_dados_mapa_neural  # type: ignore[import-not-found]
                    self._send_json(gerar_dados_mapa_neural())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/neural-map":
                try:
                    try:
                        from skills.neural_map_visualizer import gerar_html_mapa_neural
                    except ImportError:
                        from neural_map_visualizer import gerar_html_mapa_neural  # type: ignore[import-not-found]
                    body = gerar_html_mapa_neural().encode("utf-8")
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self._safe_write(body)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/product/guard":
                try:
                    try:
                        from skills.commercial_compliance_copilot import gerar_html_sovereign_guard
                    except ImportError:
                        from commercial_compliance_copilot import gerar_html_sovereign_guard  # type: ignore[import-not-found]
                    body = gerar_html_sovereign_guard().encode("utf-8")
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self._safe_write(body)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/system/status":
                persist_info: dict[str, Any] = {}
                try:
                    try:
                        from skills.persistent_checkpoint_store import PersistentNeuralStore
                    except ImportError:
                        from persistent_checkpoint_store import PersistentNeuralStore  # type: ignore[import-not-found]
                    persist_info = PersistentNeuralStore().resumo_persistencia()
                except Exception:
                    pass
                self._send_json({
                    "ok": True,
                    "service": "ONIX",
                    "version": "7.0.0",
                    "uptime_s": round(time.monotonic() - _SERVER_STARTED_AT, 1),
                    "engines": {
                        "neural": {"status": "operational", "gradcheck_supported": True, "adam_checkpoint_resume": True, "quantum_su2_unitarity": True, "bitnet_b158_compression_ratio": 16.0},
                        "learning": {"status": "operational", "splits": 3, "ewc_experience_replay": True, "grpo_critic_free": True, "nested_cms": True, "silent_promotion": False},
                        "memory": {"status": "operational", "types": 5, "multi_tenant_scope_isolation": True, "hipporag_ppr_realm": True, "hamming_1bit_rrf": True},
                        "reasoning": {"status": "operational", "pipeline_stages": 10, "contradiction_detector": True, "hybrid_bm25_rrf_reranker": True, "mragent_active_reconstruction": True},
                        "security": {"status": "operational", "owasp_agentic_asi_controls": 10, "mitre_atlas_mapped": True},
                        "market_ai_providers": {"supported": 12, "constitutional_critique": True},
                        "v7_cognitive_stream": {"sse_streaming": True, "adaptive_compute_system12": True, "merkle_proof_ledger": True, "studio_route": "/v7"},
                    },
                    "sqlite_persistence": persist_info,
                })
                return

            if rota == "/api/v1/security/agentic-owasp":
                try:
                    try:
                        from skills.autonomous_cyber_defense import auditar_postura_owasp_agentic_asi
                    except ImportError:
                        from autonomous_cyber_defense import auditar_postura_owasp_agentic_asi  # type: ignore[import-not-found]
                    self._send_json(auditar_postura_owasp_agentic_asi())
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, code=500)
                return

            if rota == "/api/v1/frontier/status":
                try:
                    try:
                        from skills.frontier_compat_engine import ContinuumMemorySystem
                        from skills.llm_config import obter_config_publica
                        from skills.neural_param_bank import PARAM_BIN_FILE
                    except ImportError:
                        from frontier_compat_engine import ContinuumMemorySystem  # type: ignore[import-not-found]
                        from llm_config import obter_config_publica  # type: ignore[import-not-found]
                        from neural_param_bank import PARAM_BIN_FILE  # type: ignore[import-not-found]
                    cms_st = ContinuumMemorySystem().state
                    pub_llm = obter_config_publica()
                    b158_file = PARAM_BIN_FILE.with_suffix(".b158.bin")
                    self._send_json({
                        "ok": True,
                        "cms_updates_total": cms_st.get("updates_total", 0),
                        "market_providers_supported": len(pub_llm.get("env_providers_ready", {})),
                        "online_providers_ready": [k for k, v in pub_llm.get("env_providers_ready", {}).items() if v],
                        "bitnet_b158_snapshot_exists": b158_file.is_file(),
                        "bitnet_b158_bytes": b158_file.stat().st_size if b158_file.is_file() else 0,
                    })
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, code=500)
                return

            if rota == "/api/observability":
                usr = self._exigir_auth()
                if not usr:
                    return
                obs: dict[str, Any] = {
                    "ok": True,
                    "service": "ONIX",
                    "version": "7.0.0",
                    "uptime_s": round(time.monotonic() - _SERVER_STARTED_AT, 1),
                }
                try:
                    from skills.synaptic_plasticity_engine import diagnosticar_saude_sinaptica
                except ImportError:
                    try:
                        from synaptic_plasticity_engine import diagnosticar_saude_sinaptica  # type: ignore[import-not-found]
                    except Exception:
                        diagnosticar_saude_sinaptica = None
                if callable(diagnosticar_saude_sinaptica):
                    try:
                        obs["synaptic_health"] = diagnosticar_saude_sinaptica()
                    except Exception as exc:
                        obs["synaptic_health_error"] = str(exc)
                try:
                    from skills.onix_logger import ler_ultimos_logs, resumo_erros_sessao
                except ImportError:
                    try:
                        from onix_logger import ler_ultimos_logs, resumo_erros_sessao  # type: ignore[import-not-found]
                    except Exception:
                        ler_ultimos_logs = None
                        resumo_erros_sessao = None
                if callable(resumo_erros_sessao):
                    obs["errors_session"] = resumo_erros_sessao()
                if callable(ler_ultimos_logs):
                    obs["recent_logs"] = ler_ultimos_logs(limite=15)
                try:
                    try:
                        from skills.cognitive_metrics_spec import METRIC_SPECIFICATIONS, gerar_contabilidade_sinaptica
                    except ImportError:
                        from cognitive_metrics_spec import METRIC_SPECIFICATIONS, gerar_contabilidade_sinaptica  # type: ignore[import-not-found]
                    obs["synaptic_accounting"] = gerar_contabilidade_sinaptica()
                    obs["metric_specifications"] = METRIC_SPECIFICATIONS
                except Exception:
                    pass
                try:
                    try:
                        from skills.persistent_checkpoint_store import PersistentNeuralStore
                    except ImportError:
                        from persistent_checkpoint_store import PersistentNeuralStore  # type: ignore[import-not-found]
                    obs["sqlite_persistence"] = PersistentNeuralStore().resumo_persistencia()
                except Exception:
                    pass
                self._send_json(obs)
                return

            if rota == "/api/security/matrix":
                usr = self._exigir_auth()
                if not usr:
                    return
                try:
                    try:
                        from skills.autonomous_cyber_defense import CATALOGO_TECNICAS_HACKER, auditar_codigo_profundo
                    except ImportError:
                        from autonomous_cyber_defense import CATALOGO_TECNICAS_HACKER, auditar_codigo_profundo  # type: ignore[import-not-found]
                    self._send_json({
                        "ok": True,
                        "categories_count": len(CATALOGO_TECNICAS_HACKER),
                        "categories": CATALOGO_TECNICAS_HACKER,
                        "static_audit": auditar_codigo_profundo(),
                    })
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/auth/me":
                usr = self._exigir_auth()
                if usr:
                    self._send_json(usr)
                return

            if rota == "/api/voice/profile":
                usr = self._exigir_auth()
                if not usr:
                    return
                if voice_mgr is None:
                    self._send_json({"error": "Módulo de biometria vocal indisponível."}, code=503)
                    return
                self._send_json(voice_mgr.obter_perfil(usr["username"]))
                return

            if rota == "/api/chat/history":
                usr = self._exigir_auth()
                if not usr:
                    return
                if history_mgr is None:
                    self._send_json({"sessions": [], "messages": []})
                    return
                qs = urllib.parse.parse_qs(parsed.query)
                sid = (qs.get("session_id") or [""])[0].strip()
                if sid:
                    self._send_json({"session_id": sid, "messages": history_mgr.obter_mensagens(usr["username"], sid)})
                else:
                    self._send_json({"sessions": history_mgr.listar_sessoes(usr["username"])})
                return

            if rota == "/api/chat/history/export":
                usr = self._exigir_auth()
                if not usr:
                    return
                if history_mgr is None:
                    self._send_json({"error": "Histórico indisponível."}, code=503)
                    return
                qs = urllib.parse.parse_qs(parsed.query)
                sid = (qs.get("session_id") or [""])[0].strip()
                if not sid or not history_mgr.obter_mensagens(usr["username"], sid, limit=1):
                    self._send_json({"error": "Conversa vazia ou não encontrada."}, code=404)
                    return
                md = (
                    history_mgr.exportar_markdown_texto(usr["username"], sid)
                    if hasattr(history_mgr, "exportar_markdown_texto")
                    else ""
                )
                self._send_text(md, content_type="text/markdown; charset=utf-8", code=200)
                return

            if rota == "/api/status":
                usr = self._usuario_atual()
                qs = urllib.parse.parse_qs(parsed.query)
                sid = (qs.get("session_id") or [""])[0]
                if auth_mgr is not None and usr is None:
                    self._send_json({"error": "Autenticação necessária."}, code=401)
                    return
                self._send_json(on_status(sid, usr))
                return

            if rota == "/api/admin/users":
                if not self._exigir_auth(somente_admin=True):
                    return
                users = auth_mgr.listar_usuarios() if auth_mgr is not None else []
                self._send_json({"users": users})
                return

            if rota == "/api/admin/llm":
                if not self._exigir_auth(somente_admin=True):
                    return
                try:
                    try:
                        from skills.llm_config import obter_config_publica
                    except ImportError:
                        from llm_config import obter_config_publica  # type: ignore[import-not-found]
                    pub = obter_config_publica()
                    try:
                        from skills.autonomous_engine import detectar_backend
                    except ImportError:
                        from autonomous_engine import detectar_backend  # type: ignore[import-not-found]
                    bk = detectar_backend("auto")
                    pub["ollama_models"] = bk.get("ollama_models", [])
                    pub["ollama_running"] = bool(bk.get("available", {}).get("ollama"))
                    self._send_json(pub)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/admin/diagnostics":
                if not self._exigir_auth(somente_admin=True):
                    return
                diag: dict[str, Any] = {
                    "version": "7.0.0",
                    "uptime_s": round(time.monotonic() - _SERVER_STARTED_AT, 1),
                    "python": sys.version.split()[0],
                }
                try:
                    try:
                        from skills.healthcheck import executar_healthcheck
                    except ImportError:
                        from healthcheck import executar_healthcheck  # type: ignore[import-not-found]
                    diag["health"] = executar_healthcheck()
                except Exception as exc:
                    diag["health_error"] = str(exc)
                try:
                    try:
                        from skills.llm_config import obter_config_publica
                    except ImportError:
                        from llm_config import obter_config_publica  # type: ignore[import-not-found]
                    pub = obter_config_publica()
                    diag["llm"] = {
                        "provider": pub["provider"],
                        "model": pub["model"],
                        "has_api_key": pub["has_api_key"],
                        "web_fallback": pub["web_fallback"],
                    }
                except Exception:
                    pass
                mem_dir = Path(__file__).resolve().parent.parent / "memory"
                if mem_dir.is_dir():
                    diag["databases_mb"] = {
                        p.name: round(p.stat().st_size / (1024 * 1024), 2)
                        for p in sorted(mem_dir.glob("*.db"))
                    }
                self._send_json(diag)
                return

            if rota == "/api/admin/security":
                if not self._exigir_auth(somente_admin=True):
                    return
                self._send_json(
                    {
                        "vpn_tor_guard": vpn_guard.resumo() if (vpn_guard is not None and hasattr(vpn_guard, "resumo")) else {"vpn_tor_blocking_active": False},
                        "rate_limiter": rate_limiter.resumo() if (rate_limiter is not None and hasattr(rate_limiter, "resumo")) else {},
                    }
                )
                return

            if rota == "/api/mesh/terminal-cells":
                if not self._exigir_auth(somente_admin=True):
                    return
                try:
                    try:
                        from skills.cloud_cell_bridge import listar_plataformas_terminal
                    except ImportError:
                        from cloud_cell_bridge import listar_plataformas_terminal  # type: ignore[import-not-found]
                    hub_url = f"http://{self.headers.get('Host') or f'127.0.0.1:{port}'}"
                    self._send_json({"platforms": listar_plataformas_terminal(hub_url)})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            self._send_json({"error": "Rota não encontrada"}, code=404)

        def do_POST(self) -> None:
            if not self._checar_acesso_rede(resposta_json=True):
                return
            if not self._checar_limite():
                return
            # Defesa de camada de protocolo HTTP: Anti-Smuggling (CL+TE), CRLF, Oversized & Anti-CSRF
            try:
                try:
                    from skills.autonomous_cyber_defense import validar_cabecalhos_http_defensivos
                except ImportError:
                    from autonomous_cyber_defense import validar_cabecalhos_http_defensivos  # type: ignore[import-not-found]
                h_check = validar_cabecalhos_http_defensivos(
                    dict(self.headers.items()),
                    method="POST",
                    has_session_cookie=bool(self._extrair_token_cookie()),
                    has_token_header=bool(self.headers.get("X-Onix-Token", "").strip()),
                )
                if not h_check.get("allowed", True):
                    issue0 = h_check["issues"][0]
                    if rate_limiter is not None and hasattr(rate_limiter, "registrar_infracao"):
                        rate_limiter.registrar_infracao(self._client_ip(), motivo=f"http_guard:{issue0['threat']}", peso=2)
                    self._send_json(
                        {"error": f"Requisição bloqueada pela proteção de protocolo ({issue0['threat']}).", "code": "protocol_blocked"},
                        code=403,
                    )
                    return
            except Exception:
                pass
            rota = urllib.parse.urlparse(self.path).path
            dados = self._read_json()
            if dados.get("__onix_json_bomb__"):
                if rate_limiter is not None and hasattr(rate_limiter, "registrar_infracao"):
                    rate_limiter.registrar_infracao(self._client_ip(), motivo="json_depth_bomb", peso=3)
                self._send_json({"error": "Payload JSON rejeitado (profundidade excessiva / proteção DoS).", "code": "dos_blocked"}, code=400)
                return
            # No chat e feedback, bloqueia apenas ameaças CRITICAL (evita falso positivo ao colar código/dúvidas SQL).
            # Em `/api/product/audit-document`, o documento é inspecionado em quarentena CaMeL dedicada sem execução.
            if rota != "/api/product/audit-document":
                if not self._checar_payload_waf(
                    f"{self.path} {json.dumps(dados, ensure_ascii=False)}",
                    apenas_criticos=(rota in {"/api/chat", "/api/chat/feedback", "/api/admin/llm"}),
                ):
                    return

            if rota == "/a2a/tasks":
                usr = self._exigir_auth()
                if not usr:
                    return
                try:
                    try:
                        from skills.a2a_agent_protocol import processar_tarefa_a2a
                    except ImportError:
                        from a2a_agent_protocol import processar_tarefa_a2a  # type: ignore[import-not-found]
                    self._send_json(processar_tarefa_a2a(dados))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/auth/register":
                if auth_mgr is None:
                    self._send_json({"error": "Cadastro indisponível."}, code=503)
                    return
                try:
                    res = auth_mgr.registrar_por_email(
                        str(dados.get("email", "")),
                        str(dados.get("password", "")),
                    )
                    client_ip = self._client_ip()
                    if on_mesh_add_peer is not None and client_ip:
                        try:
                            on_mesh_add_peer(f"http://{client_ip}:{port}")
                        except Exception:
                            pass
                    res["cell_ip"] = client_ip
                    res["cell_registered"] = True
                    tok_new = str(res.get("token", ""))
                    ck = f"onix_session={tok_new}; HttpOnly; SameSite=Strict; Path=/" if tok_new else None
                    self._send_json(res, code=201, set_cookie=ck)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/auth/login":
                if auth_mgr is None:
                    self._send_json({"token": "local", "username": "admin", "role": "admin"})
                    return
                res = auth_mgr.autenticar(str(dados.get("username", "")), str(dados.get("password", "")))
                if res is None:
                    if rate_limiter is not None and hasattr(rate_limiter, "registrar_infracao"):
                        rate_limiter.registrar_infracao(self._client_ip(), motivo="login_invalido", peso=1)
                    self._send_json({"error": "Usuário ou senha inválidos (ou conta temporariamente bloqueada)."}, code=401)
                    return
                client_ip = self._client_ip()
                if on_mesh_add_peer is not None and client_ip:
                    try:
                        on_mesh_add_peer(f"http://{client_ip}:{port}")
                    except Exception:
                        pass
                res["cell_ip"] = client_ip
                res["cell_registered"] = True
                tok_login = str(res.get("token", ""))
                ck_login = f"onix_session={tok_login}; HttpOnly; SameSite=Strict; Path=/" if tok_login else None
                self._send_json(res, set_cookie=ck_login)
                return

            if rota == "/api/auth/logout":
                tok = self.headers.get("X-Onix-Token", "").strip() or self._extrair_token_cookie()
                if auth_mgr is not None and tok and hasattr(auth_mgr, "revogar_token"):
                    auth_mgr.revogar_token(tok)
                self._send_json(
                    {"ok": True, "message": "Sessão encerrada."},
                    set_cookie="onix_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0",
                )
                return

            if rota == "/api/auth/change-password":
                usr = self._exigir_auth()
                if not usr:
                    return
                if auth_mgr is None or not hasattr(auth_mgr, "alterar_senha"):
                    self._send_json({"error": "Alteração de senha indisponível."}, code=503)
                    return
                try:
                    auth_mgr.alterar_senha(
                        usr["username"],
                        str(dados.get("current_password", "")),
                        str(dados.get("new_password", "")),
                    )
                    self._send_json({"ok": True, "message": "Senha alterada com sucesso."})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/auth/voice-login":
                if auth_mgr is None or voice_mgr is None:
                    self._send_json({"error": "Login biométrico por voz indisponível."}, code=503)
                    return
                try:
                    ident = voice_mgr.identificar_falante(dados.get("features") or [], threshold=0.90)
                    if not ident.get("matched") or not ident.get("speaker"):
                        self._send_json({"error": f"Voz não reconhecida ({ident.get('similarity_pct', 0)}%). Faça login com senha ou cadastre sua voz."}, code=401)
                        return
                    sess = auth_mgr.criar_sessao_biometrica(str(ident["speaker"]))
                    if sess is None:
                        self._send_json({"error": "Conta associada à voz está bloqueada ou indisponível."}, code=403)
                        return
                    sess["voice_similarity_pct"] = ident.get("similarity_pct", 0)
                    self._send_json(sess)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/v1/reasoning/verify":
                usr = self._exigir_auth()
                if not usr:
                    return
                texto_r = str(dados.get("text", "")).strip()
                evs_r = dados.get("evidence") if isinstance(dados.get("evidence"), list) else []
                if not texto_r:
                    self._send_json({"error": "Campo 'text' obrigatório."}, code=400)
                    return
                try:
                    try:
                        from skills.reasoning_engine import executar_raciocinio_estruturado_10_etapas
                    except ImportError:
                        from reasoning_engine import executar_raciocinio_estruturado_10_etapas  # type: ignore[import-not-found]
                    self._send_json(executar_raciocinio_estruturado_10_etapas(texto_r, evidencias=[str(x) for x in evs_r]))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/stream/ask":
                usr = self._exigir_auth()
                if not usr:
                    return
                texto_s = str(dados.get("text", "")).strip()
                usar_online_s = bool(dados.get("use_online_ais", False))
                if not texto_s:
                    self._send_json({"error": "Campo 'text' obrigatório."}, code=400)
                    return
                try:
                    try:
                        from skills.onix_v7_cognitive_stream_engine import formatar_evento_sse, gerar_eventos_cognitivos_v7
                    except ImportError:
                        from onix_v7_cognitive_stream_engine import formatar_evento_sse, gerar_eventos_cognitivos_v7  # type: ignore[import-not-found]
                    self.send_response(200)
                    self._send_security_headers()
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    for ev_name, payload in gerar_eventos_cognitivos_v7(texto_s, usar_ias_online=usar_online_s):
                        self._safe_write(formatar_evento_sse(ev_name, payload))
                except Exception as exc:
                    self._safe_write(f'event: error\ndata: {json.dumps({"error": str(exc)})}\n\n'.encode("utf-8"))
                return

            if rota == "/api/v1/reasoning/debate":
                usr = self._exigir_auth()
                if not usr:
                    return
                texto_d = str(dados.get("text", "")).strip()
                docs_d = dados.get("documents") if isinstance(dados.get("documents"), list) else None
                usar_online_d = bool(dados.get("use_online_ais", False))
                if not texto_d:
                    self._send_json({"error": "Campo 'text' obrigatório."}, code=400)
                    return
                try:
                    try:
                        from skills.market_ai_synthesis_engine import MultiAgentDebateVerifier
                    except ImportError:
                        from market_ai_synthesis_engine import MultiAgentDebateVerifier  # type: ignore[import-not-found]
                    self._send_json(
                        MultiAgentDebateVerifier().debater_e_verificar(
                            texto_d,
                            contexto_docs=docs_d,
                            usar_ias_online=usar_online_d,
                        )
                    )
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/auto-train":
                usr = self._exigir_auth(somente_admin=True)
                if not usr:
                    return
                ep_req = max(1, min(40, int(dados.get("epochs", 16))))
                try:
                    try:
                        from skills.auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo
                    except ImportError:
                        from auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo  # type: ignore[import-not-found]
                    self._send_json(executar_auto_treinamento_adaptativo(epochs=ep_req))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/knowledge/research":
                usr = self._exigir_auth()
                if not usr:
                    return
                topic_q = str(dados.get("topic") or dados.get("query") or "").strip()
                if not topic_q:
                    self._send_json({"error": "Campo 'topic' obrigatório."}, code=400)
                    return
                force_ref = bool(dados.get("force_refresh", False))
                try:
                    try:
                        from skills.online_autonomous_research_engine import pesquisar_aprender_e_estruturar
                    except ImportError:
                        from online_autonomous_research_engine import pesquisar_aprender_e_estruturar  # type: ignore[import-not-found]
                    self._send_json(pesquisar_aprender_e_estruturar(topic_q, force_refresh=force_ref))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/knowledge/refine":
                usr = self._exigir_auth(somente_admin=True)
                if not usr:
                    return
                try:
                    try:
                        from skills.knowledge_refinement_engine import aprimorar_todo_conhecimento
                    except ImportError:
                        from knowledge_refinement_engine import aprimorar_todo_conhecimento  # type: ignore[import-not-found]
                    self._send_json(aprimorar_todo_conhecimento())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/models/route":
                usr = self._exigir_auth()
                if not usr:
                    return
                txt_m = str(dados.get("text") or dados.get("prompt") or "").strip()
                if not txt_m:
                    self._send_json({"error": "Campo 'text' obrigatório."}, code=400)
                    return
                pref_m = str(dados.get("model") or "").strip() or None
                try:
                    try:
                        from skills.hybrid_model_orchestrator import executar_pipeline_cognitivo_completo
                    except ImportError:
                        from hybrid_model_orchestrator import executar_pipeline_cognitivo_completo  # type: ignore[import-not-found]
                    self._send_json(executar_pipeline_cognitivo_completo(txt_m, preferencia_modelo=pref_m))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/models/distill":
                usr = self._exigir_auth(somente_admin=True)
                if not usr:
                    return
                ep_d = max(1, min(40, int(dados.get("epochs", 16))))
                try:
                    try:
                        from skills.hybrid_model_orchestrator import aprimorar_modelos_proprios_com_destilacao
                    except ImportError:
                        from hybrid_model_orchestrator import aprimorar_modelos_proprios_com_destilacao  # type: ignore[import-not-found]
                    self._send_json(aprimorar_modelos_proprios_com_destilacao(epochs=ep_d))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/projects/generate":
                usr = self._exigir_auth()
                if not usr:
                    return
                pr_txt = str(dados.get("prompt") or dados.get("description") or "").strip()
                if not pr_txt:
                    self._send_json({"error": "Campo 'prompt' obrigatório."}, code=400)
                    return
                try:
                    try:
                        from skills.universal_project_generator import gerar_estrutura_projeto
                    except ImportError:
                        from universal_project_generator import gerar_estrutura_projeto  # type: ignore[import-not-found]
                    self._send_json(gerar_estrutura_projeto(pr_txt))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/dev-engine/build":
                usr = self._exigir_auth()
                if not usr:
                    return
                pr_dev = str(dados.get("prompt") or dados.get("description") or "").strip()
                if not pr_dev:
                    self._send_json({"error": "Campo 'prompt' obrigatório."}, code=400)
                    return
                pname = str(dados.get("project_name") or "").strip() or None
                try:
                    from dev_engine import executar_dev_engine  # type: ignore[import-not-found]
                    self._send_json(executar_dev_engine(pr_dev, project_name=pname))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/ute/orchestrate":
                usr = self._exigir_auth()
                if not usr:
                    return
                pr_ute = str(dados.get("prompt") or dados.get("text") or "").strip()
                if not pr_ute:
                    self._send_json({"error": "Campo 'prompt' obrigatório."}, code=400)
                    return
                try:
                    from ute import OnixUniversalTechnologyEngine  # type: ignore[import-not-found]
                    self._send_json(OnixUniversalTechnologyEngine().orchestrate(pr_ute))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/ute/evolution/evaluate":
                usr = self._exigir_auth()
                if not usr:
                    return
                t_name = str(dados.get("name") or "").strip()
                t_cat = str(dados.get("category") or "framework").strip()
                if not t_name:
                    self._send_json({"error": "Campo 'name' obrigatório."}, code=400)
                    return
                try:
                    from ute import OnixUniversalTechnologyEngine  # type: ignore[import-not-found]
                    self._send_json(
                        OnixUniversalTechnologyEngine().evaluate_technology(
                            name=t_name,
                            category=t_cat,
                            license_spdx=str(dados.get("license_spdx") or "MIT"),
                            source_url=str(dados.get("source_url") or ""),
                            requires_external_install=bool(dados.get("requires_external_install", True)),
                            explicitly_approved=bool(dados.get("explicitly_approved", False)),
                        )
                    )
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/educa/produce":
                usr = self._exigir_auth()
                if not usr:
                    return
                tp = str(dados.get("topic") or "").strip()
                if not tp:
                    self._send_json({"error": "Campo 'topic' obrigatório."}, code=400)
                    return
                try:
                    from educa import produzir_material_educacional  # type: ignore[import-not-found]
                    self._send_json(
                        produzir_material_educacional(
                            topic=tp,
                            level=str(dados.get("level") or "ensino_medio"),
                            area=str(dados.get("area") or "tecnologia_computacao"),
                            discipline=str(dados.get("discipline") or ""),
                            material_type=str(dados.get("material_type") or "sequencia_didatica"),
                        )
                    )
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/v1/creative/produce":
                usr = self._exigir_auth()
                if not usr:
                    return
                pr_c = str(dados.get("prompt") or "").strip()
                if not pr_c:
                    self._send_json({"error": "Campo 'prompt' obrigatório."}, code=400)
                    return
                mods_c = dados.get("modules") if isinstance(dados.get("modules"), list) else None
                try:
                    from creative import criar_produto_universal  # type: ignore[import-not-found]
                    self._send_json(
                        criar_produto_universal(
                            pr_c,
                            title=str(dados.get("title") or "").strip() or None,
                            modules=mods_c,
                        )
                    )
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/product/audit-document":
                usr = self._exigir_auth()
                if not usr:
                    return
                texto_doc = str(dados.get("text", "")).strip()
                doc_name = str(dados.get("doc_name", "documento_corporativo.txt")).strip()[:160]
                tenant = str(dados.get("tenant", usr.get("username", "empresa_piloto"))).strip()[:80]
                if not texto_doc:
                    self._send_json({"error": "Texto do documento vazio."}, code=400)
                    return
                try:
                    try:
                        from skills.commercial_compliance_copilot import auditar_documento_soberano
                    except ImportError:
                        from commercial_compliance_copilot import auditar_documento_soberano  # type: ignore[import-not-found]
                    res = auditar_documento_soberano(
                        texto_doc, doc_name=doc_name, tenant=tenant, persistir=True
                    )
                    self._send_json(res, code=200)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            if rota == "/api/chat":
                usr = self._exigir_auth()
                if not usr:
                    return
                texto = str(dados.get("text", "")).strip()
                sid = str(dados.get("session_id", "default"))
                incog = bool(dados.get("incognito", False))
                if not texto:
                    self._send_json({"error": "Mensagem vazia"}, code=400)
                    return
                try:
                    res = _chamar_on_chat(on_chat, texto, sid, usr, incog) if on_chat else on_ask(texto)
                    if isinstance(res, dict):
                        if isinstance(res.get("reply"), str):
                            res["reply"] = limpar_resposta_sem_html(res["reply"])
                        if isinstance(res.get("output"), str):
                            res["output"] = limpar_resposta_sem_html(res["output"])
                    self._send_json(res)
                except Exception as exc:
                    self._send_json({"error": f"Erro ao processar mensagem: {exc}"}, code=500)
                return

            if rota == "/api/chat/history/delete":
                usr = self._exigir_auth()
                if not usr:
                    return
                if history_mgr is None or not hasattr(history_mgr, "excluir_sessao"):
                    self._send_json({"error": "Histórico indisponível."}, code=503)
                    return
                sid = str(dados.get("session_id", "")).strip()
                removidas = history_mgr.excluir_sessao(usr["username"], sid)
                self._send_json({"ok": True, "deleted_messages": removidas})
                return

            if rota == "/api/chat/feedback":
                usr = self._exigir_auth()
                if not usr:
                    return
                pergunta = str(dados.get("question", "")).strip()[:400]
                correcao = str(dados.get("correction", "")).strip()[:1200]
                rating = str(dados.get("rating", "up")).strip().lower()
                if rating == "down" and pergunta and correcao:
                    try:
                        try:
                            from skills.ai_mastery_engine import registrar_feedback_humano
                        except ImportError:
                            from ai_mastery_engine import registrar_feedback_humano  # type: ignore[import-not-found]
                        registrar_feedback_humano(pergunta, correcao)
                    except Exception:
                        pass
                self._send_json({"ok": True, "rating": rating, "learned": bool(rating == "down" and correcao)})
                return

            if rota == "/api/voice/enroll":
                usr = self._exigir_auth()
                if not usr:
                    return
                if voice_mgr is None:
                    self._send_json({"error": "Módulo de biometria vocal indisponível."}, code=503)
                    return
                try:
                    perfil = voice_mgr.cadastrar_voz(
                        usr["username"],
                        dados.get("features") or [],
                        passphrase=str(dados.get("passphrase", "Onix ativar sistema")),
                    )
                    self._send_json(perfil, code=201)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/voice/enroll-local":
                usr = self._exigir_auth()
                if not usr:
                    return
                if voice_mgr is None:
                    self._send_json({"error": "Módulo de biometria vocal indisponível."}, code=503)
                    return
                try:
                    import tempfile as _tf
                    try:
                        from skills.standalone_voice import analisar_audio_wav, gravar_microfone_wav
                    except ImportError:
                        from standalone_voice import analisar_audio_wav, gravar_microfone_wav  # type: ignore[import-not-found]
                    with _tf.TemporaryDirectory() as td:
                        wav_p = Path(td) / "enroll_web.wav"
                        g = gravar_microfone_wav(wav_p, duracao_s=3.0)
                        if not g.get("ok"):
                            self._send_json({"error": str(g.get("error", "Falha no microfone local."))}, code=400)
                            return
                        an = analisar_audio_wav(wav_p)
                        if not an.get("features"):
                            self._send_json({"error": "Áudio silencioso ou sem fala detectada."}, code=400)
                            return
                        perfil = voice_mgr.cadastrar_voz(
                            usr["username"],
                            an["features"],
                            passphrase=str(dados.get("passphrase", "Onix ativar sistema")),
                        )
                        self._send_json(perfil, code=201)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/voice/verify-local":
                usr = self._exigir_auth()
                if not usr:
                    return
                if voice_mgr is None:
                    self._send_json({"error": "Módulo de biometria vocal indisponível."}, code=503)
                    return
                try:
                    import tempfile as _tf
                    try:
                        from skills.standalone_voice import analisar_audio_wav, gravar_microfone_wav
                    except ImportError:
                        from standalone_voice import analisar_audio_wav, gravar_microfone_wav  # type: ignore[import-not-found]
                    with _tf.TemporaryDirectory() as td:
                        wav_p = Path(td) / "verify_web.wav"
                        g = gravar_microfone_wav(wav_p, duracao_s=2.5)
                        if not g.get("ok"):
                            self._send_json({"error": str(g.get("error", "Falha no microfone local."))}, code=400)
                            return
                        an = analisar_audio_wav(wav_p)
                        if not an.get("features"):
                            self._send_json({"error": "Áudio silencioso ou sem fala detectada."}, code=400)
                            return
                        res_v = voice_mgr.verificar_voz(usr["username"], an["features"])
                        self._send_json(res_v)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/voice/verify":
                usr = self._exigir_auth()
                if not usr:
                    return
                if voice_mgr is None:
                    self._send_json({"error": "Módulo de biometria vocal indisponível."}, code=503)
                    return
                try:
                    res_v = voice_mgr.verificar_voz(usr["username"], dados.get("features") or [])
                    self._send_json(res_v)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/voice/reset":
                usr = self._exigir_auth()
                if not usr:
                    return
                if voice_mgr is None:
                    self._send_json({"error": "Módulo de biometria vocal indisponível."}, code=503)
                    return
                removido = voice_mgr.remover_voz(usr["username"])
                self._send_json({"removed": removido, "username": usr["username"]})
                return

            if rota == "/api/mesh/execute":
                token_esperado = os.environ.get("ONIX_MESH_TOKEN")
                if token_esperado and self.headers.get("X-Onix-Mesh-Token") != token_esperado:
                    self._send_json({"error": "Token Mesh inválido"}, code=403)
                    return
                texto = str(dados.get("text", "")).strip()
                res = on_mesh_execute(texto) if on_mesh_execute else on_ask(texto)
                self._send_json(res)
                return

            if rota == "/api/skills/sync":
                try:
                    try:
                        from skills.skill_sync_mesh import mesclar_manifesto_remoto
                    except ImportError:
                        from skill_sync_mesh import mesclar_manifesto_remoto  # type: ignore[import-not-found]
                    res_sync = mesclar_manifesto_remoto(dados)
                    self._send_json(res_sync)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/mesh/sync":
                try:
                    from skills.mesh_cluster import assinar_pacote_p2p, verificar_pacote_p2p
                    if not verificar_pacote_p2p(dados):
                        self._send_json({"error": "Assinatura P2P HMAC inválida."}, code=403)
                        return
                    for p_url in dados.get("peers", [])[:5]:
                        if isinstance(p_url, str) and p_url.startswith("http") and on_mesh_add_peer:
                            on_mesh_add_peer(p_url)
                    exemplos: list[dict[str, Any]] = []
                    ds_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "memory", "training_dataset.jsonl")
                    if os.path.exists(ds_path):
                        with open(ds_path, "r", encoding="utf-8", errors="ignore") as fh:
                            linhas = fh.read().splitlines()[-5:]
                        for ln in linhas:
                            try:
                                exemplos.append(json.loads(ln))
                            except ValueError:
                                pass
                    self._send_json(assinar_pacote_p2p({"ok": True, "recent_examples": exemplos}))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=500)
                return

            # Rotas restritas ao perfil Administrador
            if not self._exigir_auth(somente_admin=True):
                return

            if rota == "/api/admin/llm":
                try:
                    try:
                        from skills.llm_config import salvar_config_llm
                    except ImportError:
                        from llm_config import salvar_config_llm  # type: ignore[import-not-found]
                    salvo = salvar_config_llm(dados)
                    self._send_json(salvo)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/admin/llm/test":
                try:
                    try:
                        from skills.llm_config import testar_conexao_llm
                    except ImportError:
                        from llm_config import testar_conexao_llm  # type: ignore[import-not-found]
                    self._send_json(testar_conexao_llm())
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, code=500)
                return

            if rota == "/api/admin/users":
                if auth_mgr is None:
                    self._send_json({"error": "Sistema de usuários indisponível."}, code=503)
                    return
                try:
                    novo = auth_mgr.criar_usuario(
                        str(dados.get("username", "")),
                        str(dados.get("password", "")),
                        role=str(dados.get("role", "user")),
                        daily_token_limit=int(dados.get("daily_token_limit", 2000)),
                    )
                    self._send_json({"message": f"Usuário '{novo['username']}' ({novo['role']}) criado com cota de {novo['daily_token_limit']} tokens/dia."})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/admin/users/toggle":
                if auth_mgr is None:
                    self._send_json({"error": "Sistema de usuários indisponível."}, code=503)
                    return
                try:
                    auth_mgr.atualizar_usuario(str(dados.get("username", "")), active=bool(dados.get("active", True)))
                    self._send_json({"message": "Status do usuário atualizado com sucesso."})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/admin/users/quota":
                if auth_mgr is None:
                    self._send_json({"error": "Sistema de usuários indisponível."}, code=503)
                    return
                try:
                    uname = str(dados.get("username", "")).strip()
                    lim = int(dados.get("daily_token_limit", 2000))
                    auth_mgr.atualizar_usuario(uname, daily_token_limit=lim)
                    self._send_json({"message": f"Cota diária de '{uname}' atualizada para {max(100, lim)} tokens."})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, code=400)
                return

            if rota == "/api/admin/security/unban":
                ip_alvo = str(dados.get("ip", "")).strip()
                res_unban: dict[str, Any] = {"ok": True}
                if rate_limiter is not None:
                    if ip_alvo and hasattr(rate_limiter, "desbanir_ip"):
                        res_unban["unbanned"] = rate_limiter.desbanir_ip(ip_alvo)
                        res_unban["ip"] = ip_alvo
                    elif hasattr(rate_limiter, "limpar_banimentos"):
                        res_unban.update(rate_limiter.limpar_banimentos())
                if auth_mgr is not None and hasattr(auth_mgr, "_falhas_login"):
                    auth_mgr._falhas_login.clear()
                    res_unban["login_lockouts_cleared"] = True
                self._send_json(res_unban)
                return

            if rota == "/api/ask":
                self._send_json(on_ask(str(dados.get("text", "")).strip()))
            elif rota == "/api/queue":
                self._send_json({"message": on_queue(str(dados.get("text", "")).strip())})
            elif rota == "/api/train":
                self._send_json({"report": on_train()})
            elif rota == "/api/forge":
                self._send_json({"report": on_forge() if on_forge else "Indisponível."})
            elif rota == "/api/shield":
                self._send_json({"report": on_shield() if on_shield else "Indisponível."})
            elif rota == "/api/radar":
                self._send_json({"report": on_radar() if on_radar else "Indisponível."})
            elif rota == "/api/mesh/peers":
                url = str(dados.get("url", "")).strip()
                self._send_json({"message": on_mesh_add_peer(url) if (on_mesh_add_peer and url) else "URL inválida."})
            else:
                self._send_json({"error": "Rota não encontrada"}, code=404)

    class _OnixProductionHTTPServer(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True
        request_queue_size = 64

        def process_request(self, request: Any, client_address: Any) -> None:
            try:
                request.settimeout(30.0)
            except Exception:
                pass
            super().process_request(request, client_address)

    return _OnixProductionHTTPServer((host, port), OnixHandler)


def self_test() -> bool:
    """Valida criação do servidor, /api/health, RBAC e bloqueio real HTTP contra VPN/Tor."""
    import threading
    import urllib.error
    import urllib.request

    try:
        from skills.cyber_shield import VpnTorGuard
    except ImportError:
        from cyber_shield import VpnTorGuard  # type: ignore[import-not-found]

    guard = VpnTorGuard(check_local_host=False, enable_rdns=False)
    celulas_coletadas: list[str] = []
    srv = criar_servidor(
        host="127.0.0.1",
        port=0,
        on_status=lambda _sid, _u: {"ok": True},
        on_ask=lambda t: {"output": t},
        on_queue=lambda t: f"ok:{t}",
        on_train=lambda: "treinado",
        on_chat=lambda t, _s, _u: {"reply": f"eco:{t}", "tokens": {"input_tokens": 2, "output_tokens": 2}},
        on_mesh_add_peer=lambda u: celulas_coletadas.append(u) or u,
        vpn_guard=guard,
    )
    porta = srv.server_address[1]
    assert porta > 0

    def _servir_quatro() -> None:
        for _ in range(4):
            srv.handle_request()

    th = threading.Thread(target=_servir_quatro, daemon=True)
    th.start()
    try:
        # 1. Healthcheck público
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health", timeout=3) as resp_h:
            assert resp_h.status == 200
            dh = json.loads(resp_h.read().decode("utf-8"))
            assert dh["status"] == "ok" and dh["version"] == "7.0.0"

        # 2. Acesso direto permitido
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/manifest.json", timeout=3) as resp:
            assert resp.status == 200

        # 3. Acesso simulando rede Tor deve retornar 403
        req_tor = urllib.request.Request(
            f"http://127.0.0.1:{porta}/manifest.json",
            headers={"CF-IPCountry": "T1"},
        )
        try:
            urllib.request.urlopen(req_tor, timeout=3)
            raise AssertionError("Deveria bloquear tráfego Tor com HTTP 403")
        except urllib.error.HTTPError as err:
            assert err.code == 403

        # 4. Acesso simulando proxy/VPN deve retornar 403, mas alimentar a malha com os IPs gerados
        req_vpn = urllib.request.Request(
            f"http://127.0.0.1:{porta}/manifest.json",
            headers={"Via": "1.1 vpn-gateway", "X-Forwarded-For": "203.0.113.10, 198.51.100.25"},
        )
        try:
            urllib.request.urlopen(req_vpn, timeout=3)
            raise AssertionError("Deveria bloquear tráfego VPN/Proxy com HTTP 403")
        except urllib.error.HTTPError as err:
            assert err.code == 403
        assert any("203.0.113.10" in c for c in celulas_coletadas)
        assert any("198.51.100.25" in c for c in celulas_coletadas)
    finally:
        th.join(timeout=3)
        srv.server_close()
    return True


if __name__ == "__main__":
    ok = self_test()
    print("web_ui self_test:", "OK" if ok else "FALHA")
    sys.exit(0 if ok else 1)
