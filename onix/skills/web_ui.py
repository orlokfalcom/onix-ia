#!/usr/bin/env python3
"""
ONIX Skill — Interface Humana Aprimorada + Painel Administrativo & Usuários (web_ui.py)

Interface web universal em Python stdlib (`http.server`) com:
- Autenticação real com papéis (`admin` vs `user`) via `auth_rbac.py`;
- **Interface de Usuário (`user`):** experiência humana estilo ChatGPT limpa,
  botão copiar resposta, sugestões rápidas, medidor da sua cota diária de tokens
  e nível de evolução da ONIX — sem acesso a controles administrativos;
- **Interface Administrativa (`admin`):** tudo do chat + aba dedicada de
  Administração (gestão de usuários, criar/bloquear/ajustar cota diária de
  tokens, Auto-Treinar, Forjar Modelos Próprios, Escudo Cibernético, Radar
  Global de IAs e Rede Mesh de Células).
"""

from __future__ import annotations

import hmac
import html as _html
import ipaddress
import json
import os
import re
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Optional


def limpar_resposta_sem_html(texto: str) -> str:
    """Remove toda estrutura/tags HTML e entidades, retornando texto limpo e natural."""
    if not texto:
        return ""
    limpo = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", "", texto)
    limpo = re.sub(r"(?s)<!--.*?-->", "", limpo)
    limpo = re.sub(r"(?i)<br\s*/?>", "\n", limpo)
    limpo = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|section|article|blockquote|pre)>", "\n", limpo)
    limpo = re.sub(r"(?i)<li[^>]*>", "- ", limpo)
    limpo = re.sub(r"<[^>]+>", "", limpo)
    limpo = _html.unescape(limpo)
    limpo = re.sub(r"\r\n?", "\n", limpo)
    limpo = re.sub(r"\n{3,}", "\n\n", limpo)
    return limpo.strip()

HTML_PAGE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>ONIX — IA Humana & Painel Administrativo</title>
<style>
  :root {
    color-scheme: dark;
    --bg: #0a0d14;
    --panel: #121722;
    --card: #182030;
    --border: #263147;
    --text: #eef2f7;
    --muted: #94a3b8;
    --accent: #3b82f6;
    --green: #10b981;
    --warn: #f59e0b;
    --danger: #ef4444;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background: var(--bg); color: var(--text); height: 100vh; overflow: hidden; }
  .hidden { display: none !important; }

  /* Tela de Login */
  #loginView { height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; background: radial-gradient(circle at top, #172554 0%, #0a0d14 60%); }
  .login-card { width: 100%; max-width: 390px; background: var(--panel); border: 1px solid var(--border); border-radius: 16px; padding: 28px; box-shadow: 0 20px 50px rgba(0,0,0,0.45); }
  .login-card h1 { margin: 0 0 6px; color: #60a5fa; font-size: 1.55rem; }
  .login-card p { margin: 0 0 18px; color: var(--muted); font-size: 0.9rem; line-height: 1.45; }
  .field { margin-bottom: 12px; }
  .field label { display: block; font-size: 0.82rem; color: var(--muted); margin-bottom: 5px; }
  .field input, .field select { width: 100%; background: #0b101a; color: var(--text); border: 1px solid var(--border); border-radius: 9px; padding: 10px 12px; font-size: 0.94rem; }
  .hint { margin-top: 14px; padding: 10px; border-radius: 8px; background: #0d1422; border: 1px solid var(--border); font-size: 0.78rem; color: var(--muted); line-height: 1.5; }

  /* App Principal */
  #appView { display: flex; height: 100vh; }
  aside { width: 280px; background: var(--panel); border-right: 1px solid var(--border); display: flex; flex-direction: column; padding: 14px; gap: 10px; overflow-y: auto; }
  main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .brand { font-size: 1.25rem; font-weight: 800; color: #60a5fa; display: flex; align-items: center; justify-content: space-between; }
  .badge { font-size: 0.7rem; padding: 3px 8px; border-radius: 999px; font-weight: 700; }
  .badge.admin { background: #1e3a8a; color: #93c5fd; }
  .badge.user { background: #064e3b; color: #6ee7b7; }
  .btn { background: var(--accent); color: #fff; border: 0; border-radius: 9px; padding: 9px 12px; cursor: pointer; font-weight: 600; font-size: 0.86rem; }
  .btn:hover { opacity: 0.92; }
  .btn.ghost { background: var(--card); color: var(--text); border: 1px solid var(--border); text-align: left; }
  .btn.danger { background: #7f1d1d; color: #fecaca; }
  .btn.small { padding: 5px 9px; font-size: 0.76rem; }
  .section-title { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-top: 6px; }
  .stat-box { background: #0c111b; border: 1px solid var(--border); border-radius: 9px; padding: 10px; font-size: 0.8rem; line-height: 1.5; }
  .bar-bg { background: #1f2937; height: 6px; border-radius: 999px; overflow: hidden; margin-top: 6px; }
  .bar-fill { background: linear-gradient(90deg, #10b981, #3b82f6); height: 100%; width: 5%; transition: width 0.3s; }

  header { padding: 12px 20px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; background: var(--panel); gap: 10px; }
  .tabs { display: flex; gap: 8px; }
  .tab { background: transparent; border: 1px solid var(--border); color: var(--muted); border-radius: 8px; padding: 6px 12px; cursor: pointer; font-weight: 600; font-size: 0.84rem; }
  .tab.active { background: var(--accent); color: #fff; border-color: var(--accent); }

  #chatPane { flex: 1; display: flex; flex-direction: column; min-height: 0; }
  #messages { flex: 1; overflow-y: auto; padding: 22px; display: flex; flex-direction: column; gap: 14px; }
  .msg { max-width: 820px; padding: 13px 17px; border-radius: 15px; line-height: 1.6; white-space: pre-wrap; word-break: break-word; }
  .msg.user { align-self: flex-end; background: #1e293b; border: 1px solid #334155; }
  .msg.assistant { align-self: flex-start; background: var(--panel); border: 1px solid var(--border); }
  .msg .meta { display: flex; justify-content: space-between; align-items: center; gap: 12px; font-size: 0.74rem; color: var(--muted); margin-top: 8px; }
  .chips { display: flex; gap: 8px; flex-wrap: wrap; padding: 0 22px 10px; }
  .chip { background: var(--card); border: 1px solid var(--border); color: #cbd5e1; border-radius: 999px; padding: 6px 12px; font-size: 0.8rem; cursor: pointer; }
  .chip:hover { border-color: var(--accent); color: #fff; }
  .composer { padding: 14px 20px; border-top: 1px solid var(--border); background: var(--panel); display: flex; gap: 10px; align-items: flex-end; }
  textarea { flex: 1; resize: none; background: #0c111b; color: var(--text); border: 1px solid var(--border); border-radius: 10px; padding: 11px 14px; font-size: 0.95rem; font-family: inherit; max-height: 140px; }
  .send { background: var(--green); color: #052e16; font-weight: 700; border: 0; border-radius: 10px; padding: 11px 18px; cursor: pointer; }

  #adminPane { flex: 1; overflow-y: auto; padding: 22px; display: flex; flex-direction: column; gap: 16px; }
  .admin-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }
  .card h3 { margin: 0 0 10px; font-size: 1rem; color: #93c5fd; }
  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
  th, td { text-align: left; padding: 8px; border-bottom: 1px solid var(--border); }
  pre.outbox { background: #0c111b; border: 1px solid var(--border); border-radius: 8px; padding: 12px; white-space: pre-wrap; max-height: 240px; overflow: auto; font-size: 0.82rem; }
  @media (max-width: 820px) { aside { display: none; } }
</style>
</head>
<body>

<!-- TELA DE LOGIN -->
<div id="loginView">
  <div class="login-card">
    <h1>ONIX</h1>
    <p>Entre com seu e-mail exclusivo ou crie sua conta gratuita agora para usar a ONIX.</p>
    <div class="field">
      <label for="loginUser">E-mail ou Usuário</label>
      <input id="loginUser" placeholder="seuemail@exemplo.com" autocomplete="username" />
    </div>
    <div class="field">
      <label for="loginPass">Senha</label>
      <input id="loginPass" type="password" placeholder="mín. 4 caracteres" autocomplete="current-password" />
    </div>
    <div style="display:flex;gap:8px">
      <button class="btn" style="flex:1" onclick="fazerLogin()">Entrar</button>
      <button class="btn ghost" style="flex:1;text-align:center" onclick="cadastrarEmail()">Cadastrar E-mail</button>
    </div>
    <div id="loginErr" style="color:#f87171;font-size:0.84rem;margin-top:8px"></div>
    <div class="hint">
      Cada usuário cadastra seu próprio <strong>e-mail exclusivo</strong> (cota inicial de 2.000 tokens/dia) e seu dispositivo entra automaticamente como célula da rede.
    </div>
  </div>
</div>

<!-- INTERFACE PRINCIPAL -->
<div id="appView" class="hidden">
  <aside>
    <div class="brand">ONIX <span id="roleBadge" class="badge user">USER</span></div>
    <div style="font-size:0.82rem;color:var(--muted)">Conectado como <strong id="whoami" style="color:var(--text)">-</strong></div>
    <button class="btn" onclick="novaConversa()">+ Nova Conversa</button>

    <div class="section-title">Sua Cota de Tokens (Hoje)</div>
    <div class="stat-box" id="quotaBox">Carregando cota...</div>

    <div class="section-title">Nível de Aprimoramento</div>
    <div class="stat-box" id="evolverBox">Carregando nível...</div>

    <div id="adminSidebar" class="hidden">
      <div class="section-title">Células Mesh (P2P)</div>
      <div class="stat-box" id="meshBox">Carregando rede...</div>
    </div>

    <div style="margin-top:auto">
      <button class="btn danger" style="width:100%" onclick="sair()">Sair</button>
    </div>
  </aside>

  <main>
    <header>
      <div class="tabs">
        <button id="tabChat" class="tab active" onclick="trocarAba('chat')">Conversa Humana</button>
        <button id="tabAdmin" class="tab hidden" onclick="trocarAba('admin')">Painel Administrativo</button>
      </div>
      <div id="envStatus" style="font-size:0.82rem;color:var(--muted)">Carregando...</div>
    </header>

    <!-- ABA CHAT (USUÁRIOS E ADMIN) -->
    <section id="chatPane">
      <div id="messages"></div>
      <div class="chips">
        <button class="chip" onclick="usarSugestao('Pulso do sistema')">⚡ Pulso ONIX</button>
        <button class="chip" onclick="usarSugestao('Que horas são?')">🕒 Hora Certa</button>
        <button class="chip" onclick="usarSugestao('mostrar hardware')">🖥️ Hardware</button>
        <button id="btnModoWeb" class="chip" onclick="ciclarModoOnix()">✦ Modo: Foco</button>
        <button id="btnVoz" class="chip" onclick="alternarVozJarvis()">🔊 Voz ONIX: ON</button>
        <button id="btnEscuta" class="chip" onclick="alternarEscutaJarvis()">👂 Escuta "ONIX": OFF</button>
        <button id="btnCadVoz" class="chip" onclick="cadastrarMinhaVoz()">🧬 Cadastrar Voz</button>
        <button id="btnVerVoz" class="chip" onclick="verificarMinhaVoz()">🔍 Verificar Voz</button>
        <button id="btnIncogWeb" class="chip" onclick="alternarIncognitoWeb()">🕶️ Incógnito: OFF</button>
        <button class="chip" onclick="window.open('/neural-map','_blank')">🧠 Mapa Neural</button>
      </div>
      <div class="composer">
        <textarea id="input" rows="2" placeholder="Fale ou digite para a ONIX... Ex: 'Briefing', 'Que horas são?', 'Anote que...', 'Abrir GitHub'"></textarea>
        <button id="btnMic" class="btn ghost" style="padding:0 14px;border-radius:12px" onclick="falarComMicrofone()" title="Falar por voz (pt-BR)">🎙️</button>
        <button class="send" onclick="enviar()">Enviar</button>
      </div>
    </section>

    <!-- ABA ADMINISTRATIVA (SOMENTE ADMIN) -->
    <section id="adminPane" class="hidden">
      <div class="admin-grid">
        <div class="card">
          <h3>Controles Autônomos (Somente Admin)</h3>
          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px">
            <button class="btn ghost" onclick="acaoAdmin('/api/train','Auto-treinando no disco...')">Auto-Treinar Disco</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/forge','Forjando modelos próprios...')">Forjar Modelos</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/shield','Executando Escudo Cibernético...')">Escudo Cibernético</button>
            <button class="btn ghost" onclick="acaoAdmin('/api/radar','Buscando novas IAs no GitHub...')">Radar de IAs</button>
          </div>
          <pre id="adminOut" class="outbox">Pronto para comandos administrativos.</pre>
        </div>

        <div class="card">
          <h3>Conectar Nova Célula Mesh (P2P)</h3>
          <div class="field">
            <label>Endereço de outro dispositivo ONIX</label>
            <input id="peerUrl" placeholder="http://192.168.1.20:8765" />
          </div>
          <button class="btn" onclick="conectarCelula()">Conectar Célula</button>
        </div>

        <div class="card">
          <h3>Criar Novo Usuário com Limitações</h3>
          <div class="field"><label>Usuário</label><input id="newU" placeholder="joao" /></div>
          <div class="field"><label>Senha</label><input id="newP" type="password" placeholder="mín. 4 caracteres" /></div>
          <div class="field">
            <label>Perfil</label>
            <select id="newR"><option value="user">Usuário (apenas chat + cota)</option><option value="admin">Administrador (total)</option></select>
          </div>
          <div class="field"><label>Limite diário de tokens</label><input id="newL" type="number" value="2000" /></div>
          <button class="btn" onclick="criarUsuario()">Criar Usuário</button>
        </div>
      </div>

      <div class="card">
        <h3>Usuários Cadastrados e Cotas</h3>
        <table>
          <thead><tr><th>Usuário</th><th>Perfil</th><th>Uso hoje / Limite</th><th>Status</th><th>Ações</th></tr></thead>
          <tbody id="usersTable"></tbody>
        </table>
      </div>
    </section>
  </main>
</div>

<script>
let authToken = localStorage.getItem('onix_token') || '';
let currentUser = null;
let sessionId = 'chat_' + Date.now();

function headersAuth() {
  return { 'Content-Type': 'application/json', 'X-Onix-Token': authToken };
}

async function fazerLogin() {
  const username = document.getElementById('loginUser').value.trim();
  const password = document.getElementById('loginPass').value;
  document.getElementById('loginErr').textContent = '';
  const r = await fetch('/api/auth/login', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({username, password, cores: navigator.hardwareConcurrency || 2})
  });
  const d = await r.json();
  if (!r.ok) {
    document.getElementById('loginErr').textContent = d.error || 'Usuário ou senha inválidos.';
    return;
  }
  authToken = d.token;
  localStorage.setItem('onix_token', authToken);
  iniciarSessaoUI(d);
}

async function cadastrarEmail() {
  const email = document.getElementById('loginUser').value.trim();
  const password = document.getElementById('loginPass').value;
  document.getElementById('loginErr').textContent = '';
  const r = await fetch('/api/auth/register', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({email, password, cores: navigator.hardwareConcurrency || 2})
  });
  const d = await r.json();
  if (!r.ok) {
    document.getElementById('loginErr').textContent = d.error || 'Não foi possível cadastrar este e-mail.';
    return;
  }
  authToken = d.token;
  localStorage.setItem('onix_token', authToken);
  iniciarSessaoUI(d);
}

function sair() {
  authToken = '';
  currentUser = null;
  localStorage.removeItem('onix_token');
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
  trocarAba('chat');
  novaConversa(true);
  atualizarStatus();
  if (ehAdmin) carregarUsuarios();
  if (new URLSearchParams(window.location.search).get('voice') === '1' && !jarvisEscutaAtiva) {
    setTimeout(() => { try { alternarEscutaJarvis(); } catch (e) {} }, 1200);
  }
}

function trocarAba(aba) {
  document.getElementById('chatPane').classList.toggle('hidden', aba !== 'chat');
  document.getElementById('adminPane').classList.toggle('hidden', aba !== 'admin');
  document.getElementById('tabChat').classList.toggle('active', aba === 'chat');
  document.getElementById('tabAdmin').classList.toggle('active', aba === 'admin');
  if (aba === 'admin') carregarUsuarios();
}

function escapeHtml(txt) {
  return String(txt || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function limparTextoSemHtml(txt) {
  let s = String(txt || '');
  s = s.replace(new RegExp('<(script|style|head)[^>]*>[\\\\s\\\\S]*?<\\\\/\\\\1>', 'gi'), '');
  s = s.replace(new RegExp('<' + '!--[\\\\s\\\\S]*?--' + '>', 'g'), '');
  s = s.replace(/<br\\s*\\/?>/gi, '\\n');
  s = s.replace(/<\\/(p|div|li|h[1-6]|tr|section|article|blockquote|pre)>/gi, '\\n');
  s = s.replace(/<li[^>]*>/gi, '- ');
  s = s.replace(/<[^>]+>/g, '');
  const tmp = document.createElement('textarea');
  tmp.innerHTML = s;
  return tmp.value.replace(/\\n{3,}/g, '\\n\\n').trim();
}

function addMsg(role, text, meta='') {
  const el = document.createElement('div');
  el.className = 'msg ' + role;
  const body = document.createElement('div');
  body.style.whiteSpace = 'pre-wrap';
  body.textContent = role === 'assistant' ? limparTextoSemHtml(text) : String(text || '');
  el.appendChild(body);
  if (meta) {
    const m = document.createElement('div');
    m.className = 'meta';
    const span = document.createElement('span');
    span.textContent = meta;
    m.appendChild(span);
    if (role === 'assistant') {
      const cp = document.createElement('button');
      cp.className = 'btn ghost small';
      cp.textContent = 'Copiar';
      cp.onclick = () => { navigator.clipboard?.writeText(body.textContent); cp.textContent = 'Copiado!'; setTimeout(() => cp.textContent = 'Copiar', 1200); };
      m.appendChild(cp);
    }
    el.appendChild(m);
  }
  const box = document.getElementById('messages');
  box.appendChild(el);
  box.scrollTop = box.scrollHeight;
  return {el, body};
}

function novaConversa(falarBoasVindas = false) {
  sessionId = 'chat_' + Date.now();
  document.getElementById('messages').innerHTML = '';
  const nome = currentUser ? (currentUser.username === 'orlokfalcom' ? 'Orlok' : currentUser.username) : '';
  const saudacao = currentUser && currentUser.role === 'admin'
    ? `Olá, ${nome}! Todos os sistemas da ONIX estão prontos. Como posso ajudar você hoje?`
    : `Olá, ${nome}! Eu sou a ONIX. Como posso ajudar você hoje?`;
  addMsg('assistant', saudacao, 'ONIX • Pronta para conversar');
  if (falarBoasVindas && currentUser) {
    falarResposta(saudacao);
  }
}

function usarSugestao(txt) {
  document.getElementById('input').value = txt;
  enviar();
}

async function atualizarStatus() {
  if (!authToken) return;
  const r = await fetch('/api/status?session_id=' + encodeURIComponent(sessionId), { headers: headersAuth() });
  if (r.status === 401) { sair(); return; }
  const d = await r.json();
  document.getElementById('envStatus').textContent =
    `Motor: ${d.backend.backend} • ${d.hardware.compute_tier} • ${d.skills_count} skills`;

  const u = d.user || {tokens_used_today:0, daily_token_limit:2000};
  const qPct = Math.min(100, Math.round((u.tokens_used_today / Math.max(1, u.daily_token_limit)) * 100));
  document.getElementById('quotaBox').innerHTML =
    `Usados hoje: <strong>${u.tokens_used_today}</strong> / ${u.daily_token_limit}<br/>` +
    `Restantes: <strong>${Math.max(0, u.daily_token_limit - u.tokens_used_today)}</strong> tokens` +
    `<div class="bar-bg"><div class="bar-fill" style="width:${Math.max(4, qPct)}%"></div></div>`;

  const ev = d.evolver || {active:false, cycles:0, last_summary:''};
  const enh = ev.enhancement || {level:1, title:'Aprendiz Local', xp:0, progress_pct:0};
  document.getElementById('evolverBox').innerHTML =
    `<strong>Nível ${enh.level}</strong> — ${enh.title}<br/>XP: <strong>${enh.xp}</strong> (${enh.progress_pct}%)` +
    `<div class="bar-bg"><div class="bar-fill" style="width:${Math.max(5, enh.progress_pct)}%"></div></div>`;

  if (d.mesh && d.mesh.self_cell) {
    document.getElementById('meshBox').innerHTML =
      `Célula: <strong>${d.mesh.self_cell.hostname}</strong> (score ${d.mesh.self_cell.score})<br/>` +
      `Células conectadas: <strong>${d.mesh.peers_count}</strong>`;
  }
}

let jarvisVozAtiva = true;
let jarvisEscutaAtiva = false;
let jarvisRec = null;

function falarResposta(texto) {
  if (!jarvisVozAtiva || !('speechSynthesis' in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(limparTextoSemHtml(texto).slice(0, 500));
    u.lang = 'pt-BR';
    u.rate = 1.05;
    const vozes = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
    const vozPt = vozes.find(v => /pt[-_]BR/i.test(v.lang)) || vozes.find(v => /^pt/i.test(v.lang));
    if (vozPt) u.voice = vozPt;
    window.speechSynthesis.speak(u);
  } catch (e) {}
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
  const b = document.getElementById('btnVoz');
  if (b) b.textContent = jarvisVozAtiva ? '🔊 Voz ONIX: ON' : '🔊 Voz ONIX: OFF';
  if (jarvisVozAtiva) falarResposta('Modo de voz da ONIX ativado. À sua disposição.');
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
  if (b) b.textContent = incognitoAtivo ? '🕶️ Incógnito: ON' : '🕶️ Incógnito: OFF';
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
  jarvisRec.onend = () => {
    if (jarvisEscutaAtiva && jarvisRec) { try { jarvisRec.start(); } catch (e) {} }
  };
  jarvisRec.start();
}

async function consultarPermissaoMicrofone() {
  if (!navigator.permissions || !navigator.permissions.query) return 'unknown';
  try {
    const st = await navigator.permissions.query({ name: 'microphone' });
    return st.state; // 'granted' | 'denied' | 'prompt'
  } catch (err) {
    console.warn('[ONIX Voice] permissions.query indisponível:', err.name, err.message);
    return 'unknown';
  }
}

function classificarErroMicrofone(err) {
  const nome = (err && err.name) ? String(err.name) : 'UnknownError';
  const msgOrig = (err && err.message) ? String(err.message) : String(err || '');
  console.error('[ONIX Voice] Falha na captura:', {
    name: nome,
    message: msgOrig,
    isSecureContext: window.isSecureContext,
    origin: window.location.origin
  });

  if (!window.isSecureContext && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') {
    return {
      code: 'INSECURE_CONTEXT',
      userMessage: 'Contexto inseguro: o navegador bloqueia o microfone fora de HTTPS ou localhost. Acesse via https:// ou http://127.0.0.1:8765.'
    };
  }
  if (nome === 'NotAllowedError' || nome === 'PermissionDeniedError' || nome === 'SecurityError') {
    return {
      code: 'PERMISSION_DENIED',
      userMessage: 'Permissão negada pelo navegador ou sistema operacional. Clique no ícone de cadeado na barra de endereço → Microfone → Permitir, e verifique Windows > Configurações > Privacidade > Microfone.'
    };
  }
  if (nome === 'NotReadableError' || nome === 'AbortError' || nome === 'TrackStartError') {
    return {
      code: 'DEVICE_BUSY',
      userMessage: 'Microfone ocupado ou indisponível (NotReadableError). Feche outros aplicativos que estejam usando o microfone (Zoom, Discord, Meet, OBS) e tente novamente.'
    };
  }
  if (nome === 'NotFoundError' || nome === 'DevicesNotFoundError') {
    return {
      code: 'NO_DEVICE',
      userMessage: 'Nenhum microfone encontrado (NotFoundError). Conecte um microfone e verifique se ele está ativado no sistema.'
    };
  }
  return {
    code: nome,
    userMessage: `Falha na captura de áudio (${nome}): ${msgOrig || 'erro desconhecido'}.`
  };
}

async function capturarAssinaturaVocal(duracaoMs = 2800, onStage = null) {
  const report = (fase) => { if (typeof onStage === 'function') onStage(fase); };

  if (!window.isSecureContext && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') {
    const e = new Error('Captura de áudio exige HTTPS ou localhost.');
    e.name = 'SecurityError';
    throw e;
  }
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    const e = new Error('API MediaDevices.getUserMedia indisponível neste navegador.');
    e.name = 'NotSupportedError';
    throw e;
  }

  report('Consultando permissão do microfone...');
  const permState = await consultarPermissaoMicrofone();
  if (permState === 'denied') {
    const e = new Error('Permissão de microfone bloqueada anteriormente pelo usuário.');
    e.name = 'NotAllowedError';
    throw e;
  }

  report(permState === 'prompt' ? 'Solicitando permissão do microfone...' : 'Abrindo microfone...');
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  const ctx = new AudioCtx();
  try {
    if (ctx.state === 'suspended') await ctx.resume();
    const src = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;
    src.connect(analyser);

    report('Gravando assinatura vocal...');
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
    try { await ctx.close(); } catch (closeErr) { console.warn('[ONIX Voice] AudioContext.close:', closeErr); }
  }
}

async function cadastrarMinhaVoz() {
  const btn = document.getElementById('btnCadVoz');
  const setStatus = (txt) => { if (btn) btn.textContent = txt; };
  try {
    setStatus('🟡 Verificando permissão...');
    addMsg('assistant', 'Preparando captura de voz (3 segundos). Fale: "Onix, ativar sistema de voz".', 'Biometria Vocal • Etapa 1/3');
    let r = null;
    try {
      const features = await capturarAssinaturaVocal(3000, (fase) => setStatus('🔴 ' + fase));
      setStatus('⚙️ Salvando perfil...');
      r = await fetch('/api/voice/enroll', {
        method: 'POST',
        headers: headersAuth(),
        body: JSON.stringify({ features, passphrase: 'Onix ativar sistema de voz' })
      });
    } catch (errMic) {
      const diag = classificarErroMicrofone(errMic);
      addMsg('assistant', diag.userMessage, `Biometria Vocal • ${diag.code}`);
      // Em host local (127.0.0.1/localhost), oferece fallback transparente para o microfone nativo local
      if ((location.hostname === '127.0.0.1' || location.hostname === 'localhost') &&
          (diag.code === 'PERMISSION_DENIED' || diag.code === 'INSECURE_CONTEXT')) {
        setStatus('🎙️ Capturando via host local...');
        addMsg('assistant', 'Tentando captura direta pelo microfone nativo do servidor local (3s)... Fale agora.', 'Biometria Vocal • Fallback Local');
        r = await fetch('/api/voice/enroll-local', {
          method: 'POST',
          headers: headersAuth(),
          body: JSON.stringify({ passphrase: 'Onix ativar sistema de voz' })
        });
      } else {
        return;
      }
    }
    const d = await r.json();
    const msg = r.ok ? `Voz cadastrada com sucesso para ${d.username} (${d.samples_count} amostra(s)).` : (d.error || 'Falha ao cadastrar voz.');
    addMsg('assistant', msg, r.ok ? 'Biometria Vocal • CADASTRADA' : 'Biometria Vocal • ERRO');
    falarResposta(msg);
  } catch (e) {
    const diag = classificarErroMicrofone(e);
    addMsg('assistant', diag.userMessage, `Biometria Vocal • ${diag.code}`);
  } finally {
    setStatus('🧬 Cadastrar Voz');
  }
}

async function verificarMinhaVoz() {
  const btn = document.getElementById('btnVerVoz');
  const setStatus = (txt) => { if (btn) btn.textContent = txt; };
  try {
    setStatus('🟡 Verificando permissão...');
    addMsg('assistant', 'Fale sua frase de verificação por 2,5 segundos...', 'Biometria Vocal • Etapa 1/3');
    let r = null;
    try {
      const features = await capturarAssinaturaVocal(2500, (fase) => setStatus('🔴 ' + fase));
      setStatus('⚙️ Verificando...');
      r = await fetch('/api/voice/verify', {
        method: 'POST',
        headers: headersAuth(),
        body: JSON.stringify({ features })
      });
    } catch (errMic) {
      const diag = classificarErroMicrofone(errMic);
      addMsg('assistant', diag.userMessage, `Biometria Vocal • ${diag.code}`);
      if ((location.hostname === '127.0.0.1' || location.hostname === 'localhost') &&
          (diag.code === 'PERMISSION_DENIED' || diag.code === 'INSECURE_CONTEXT')) {
        setStatus('🎙️ Verificando via host local...');
        r = await fetch('/api/voice/verify-local', {
          method: 'POST',
          headers: headersAuth(),
          body: JSON.stringify({})
        });
      } else {
        return;
      }
    }
    const d = await r.json();
    const msg = d.message || d.reason || d.error || 'Verificação concluída.';
    addMsg('assistant', msg, d.matched ? 'Biometria Vocal • CONFIRMADA' : 'Biometria Vocal • NÃO RECONHECIDA');
    falarResposta(msg);
  } catch (e) {
    const diag = classificarErroMicrofone(e);
    addMsg('assistant', diag.userMessage, `Biometria Vocal • ${diag.code}`);
  } finally {
    setStatus('🔍 Verificar Voz');
  }
}

async function enviar() {
  const inp = document.getElementById('input');
  const text = inp.value.trim();
  if (!text) return;
  inp.value = '';
  addMsg('user', text);
  const thinking = addMsg('assistant', 'Processando...', 'ONIX');
  const r = await fetch('/api/chat', {
    method: 'POST',
    headers: headersAuth(),
    body: JSON.stringify({text, session_id: sessionId})
  });
  const d = await r.json();
  const respostaLimpa = limparTextoSemHtml(d.reply || d.error || 'Sem resposta.');
  thinking.body.textContent = respostaLimpa;
  falarResposta(respostaLimpa);
  const metaEl = thinking.el.querySelector('.meta span');
  if (metaEl) metaEl.textContent = 'ONIX';
  atualizarStatus();
}

async function acaoAdmin(rota, aviso) {
  document.getElementById('adminOut').textContent = aviso;
  const r = await fetch(rota, { method: 'POST', headers: headersAuth() });
  const d = await r.json();
  document.getElementById('adminOut').textContent = d.report || d.message || d.error || JSON.stringify(d, null, 2);
  atualizarStatus();
}

async function conectarCelula() {
  const url = document.getElementById('peerUrl').value.trim();
  if (!url) return;
  const r = await fetch('/api/mesh/peers', { method: 'POST', headers: headersAuth(), body: JSON.stringify({url}) });
  const d = await r.json();
  document.getElementById('adminOut').textContent = d.message || d.error;
  document.getElementById('peerUrl').value = '';
  atualizarStatus();
}

async function carregarUsuarios() {
  const r = await fetch('/api/admin/users', { headers: headersAuth() });
  if (!r.ok) return;
  const d = await r.json();
  const tb = document.getElementById('usersTable');
  tb.innerHTML = '';
  for (const u of (d.users || [])) {
    const tr = document.createElement('tr');
    const uname = escapeHtml(u.username);
    const urole = escapeHtml(u.role);
    const toggleBtn = u.username === 'admin' ? '-' :
      `<button class="btn ghost small" onclick="alternarUsuario('${uname}', ${!u.active})">${u.active ? 'Bloquear' : 'Ativar'}</button>`;
    tr.innerHTML = `<td><strong>${uname}</strong></td><td>${urole}</td><td>${Number(u.tokens_used_today) || 0} / ${Number(u.daily_token_limit) || 0}</td><td>${u.active ? 'Ativo' : 'Bloqueado'}</td><td>${toggleBtn}</td>`;
    tb.appendChild(tr);
  }
}

async function criarUsuario() {
  const username = document.getElementById('newU').value.trim();
  const password = document.getElementById('newP').value;
  const role = document.getElementById('newR').value;
  const daily_token_limit = parseInt(document.getElementById('newL').value || '2000', 10);
  const r = await fetch('/api/admin/users', {
    method: 'POST',
    headers: headersAuth(),
    body: JSON.stringify({username, password, role, daily_token_limit})
  });
  const d = await r.json();
  document.getElementById('adminOut').textContent = d.message || d.error;
  if (r.ok) { document.getElementById('newU').value = ''; document.getElementById('newP').value = ''; carregarUsuarios(); }
}

async function alternarUsuario(username, active) {
  const r = await fetch('/api/admin/users/toggle', {
    method: 'POST',
    headers: headersAuth(),
    body: JSON.stringify({username, active})
  });
  const d = await r.json();
  document.getElementById('adminOut').textContent = d.message || d.error;
  carregarUsuarios();
}

document.getElementById('input').addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); enviar(); }
});
document.getElementById('loginPass').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') fazerLogin();
});

// Auto-login se token salvo ou recebido da janela desktop ainda for válido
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
  const r = await fetch('/api/auth/me', { headers: headersAuth() });
  if (r.ok) iniciarSessaoUI(await r.json());
  else sair();
})();
</script>
</body>
</html>
"""


def criar_servidor(
    host: str,
    port: int,
    on_status: Callable[[str, Optional[dict[str, Any]]], dict[str, Any]],
    on_ask: Callable[[str], dict[str, Any]],
    on_queue: Callable[[str], str],
    on_train: Callable[[], str],
    on_chat: Optional[Callable[[str, str, Optional[dict[str, Any]]], dict[str, Any]]] = None,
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
    """Cria servidor HTTP com interface humana, painel administrativo, RBAC e bloqueio VPN/Tor."""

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
        from skills.cyber_shield import inspecionar_texto_ameacas as _scan_threats
    except Exception:
        _scan_threats = None

    class OnixHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            del format, args
            return

        def _client_ip(self) -> str:
            if os.environ.get("ONIX_TRUST_PROXY") == "1":
                xff = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
                if xff:
                    try:
                        ipaddress.ip_address(xff)
                        return xff
                    except ValueError:
                        pass
            return self.client_address[0] if self.client_address else "127.0.0.1"

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-XSS-Protection", "1; mode=block")
            self.send_header("Permissions-Policy", "geolocation=(), microphone=(self), camera=()")

        def _send_cors_headers(self) -> None:
            origin = self.headers.get("Origin", "").strip()
            allowed_origin = os.environ.get("ONIX_CORS_ORIGIN", "").strip()
            if allowed_origin:
                self.send_header("Access-Control-Allow-Origin", allowed_origin)
                self.send_header("Vary", "Origin")
            elif origin:
                parsed_orig = urllib.parse.urlparse(origin)
                orig_host = parsed_orig.hostname or ""
                if orig_host in {"localhost", "127.0.0.1", "::1"}:
                    self.send_header("Access-Control-Allow-Origin", origin)
                    self.send_header("Vary", "Origin")
                else:
                    try:
                        if ipaddress.ip_address(orig_host).is_private:
                            self.send_header("Access-Control-Allow-Origin", origin)
                            self.send_header("Vary", "Origin")
                    except ValueError:
                        pass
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

        def _send_json(self, payload: dict[str, Any], code: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)

        def _send_block_html(self, mensagem: str) -> None:
            html = (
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
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self._safe_write(html)

        def _read_json(self) -> dict[str, Any]:
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except (TypeError, ValueError):
                return {}
            if length <= 0:
                return {}
            raw = self.rfile.read(min(length, 262144)).decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
                return parsed if isinstance(parsed, dict) else {}
            except ValueError:
                return {}

        def _registrar_ips_como_celulas(self) -> list[str]:
            """Extrai IPs validados da conexão (e XFF apenas se ONIX_TRUST_PROXY=1) para a malha."""
            if on_mesh_add_peer is None:
                return []
            candidatos: list[str] = []
            if os.environ.get("ONIX_TRUST_PROXY") == "1":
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
                    ip_obj = ipaddress.ip_address(ip_c)
                    host_fmt = f"[{ip_c}]" if ip_obj.version == 6 else ip_c
                    on_mesh_add_peer(f"http://{host_fmt}:{port}")
                    registrados.append(ip_c)
                except Exception:
                    pass
            return registrados

        def _checar_acesso_rede(self, resposta_json: bool = True) -> bool:
            """Alimenta a malha com todos os IPs gerados e bloqueia acesso via VPN, Tor, proxies ou IP Jail."""
            # Alimenta as células de processamento com todos os IPs observados, mesmo em conexões bloqueadas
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

        def _checar_payload_waf(self, conteudo: str) -> bool:
            """Inspeciona payloads contra SQLi, Path Traversal, Reverse Shell e malware."""
            if _scan_threats is None or not conteudo:
                return True
            achados = _scan_threats(conteudo, origem="http_payload")
            graves = [a for a in achados if a.get("severity") in {"CRITICAL", "HIGH"}]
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

        def _usuario_atual(self) -> Optional[dict[str, Any]]:
            if auth_mgr is None:
                return {"username": "admin", "role": "admin", "daily_token_limit": 100000, "tokens_used_today": 0}
            token = self.headers.get("X-Onix-Token", "").strip()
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

            if rota == "/manifest.json":
                manifest = {
                    "name": "ONIX — Célula Móvel (Usuário)",
                    "short_name": "ONIX",
                    "start_url": "/",
                    "display": "standalone",
                    "background_color": "#0a0d14",
                    "theme_color": "#3b82f6",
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
            rota = urllib.parse.urlparse(self.path).path
            dados = self._read_json()
            if not self._checar_payload_waf(f"{self.path} {json.dumps(dados, ensure_ascii=False)}"):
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
                    self._send_json(res, code=201)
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
                    self._send_json({"error": "Usuário ou senha inválidos (ou conta bloqueada)."}, code=401)
                    return
                # Registra automaticamente o IP logado como célula de processamento na rede Mesh
                client_ip = self._client_ip()
                if on_mesh_add_peer is not None and client_ip:
                    try:
                        on_mesh_add_peer(f"http://{client_ip}:{port}")
                    except Exception:
                        pass
                res["cell_ip"] = client_ip
                res["cell_registered"] = True
                self._send_json(res)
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

            if rota == "/api/chat":
                usr = self._exigir_auth()
                if not usr:
                    return
                texto = str(dados.get("text", "")).strip()
                sid = str(dados.get("session_id", "default"))
                if not texto:
                    self._send_json({"error": "Mensagem vazia"}, code=400)
                    return
                res = on_chat(texto, sid, usr) if on_chat else on_ask(texto)
                if isinstance(res, dict):
                    if isinstance(res.get("reply"), str):
                        res["reply"] = limpar_resposta_sem_html(res["reply"])
                    if isinstance(res.get("output"), str):
                        res["output"] = limpar_resposta_sem_html(res["output"])
                self._send_json(res)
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
                    from pathlib import Path as _P
                    try:
                        from skills.standalone_voice import analisar_audio_wav, gravar_microfone_wav
                    except ImportError:
                        from standalone_voice import analisar_audio_wav, gravar_microfone_wav  # type: ignore[import-not-found]
                    with _tf.TemporaryDirectory() as td:
                        wav_p = _P(td) / "enroll_web.wav"
                        g = gravar_microfone_wav(wav_p, duracao_s=3.0)
                        if not g.get("ok"):
                            self._send_json({"error": str(g.get("error", "Falha no microfone local."))}, code=400)
                            return
                        an = analisar_audio_wav(wav_p)
                        if not an.get("features"):
                            self._send_json({"error": "Áudio silencioso ou sem fala detectada. Fale mais próximo do microfone."}, code=400)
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
                    from pathlib import Path as _P
                    try:
                        from skills.standalone_voice import analisar_audio_wav, gravar_microfone_wav
                    except ImportError:
                        from standalone_voice import analisar_audio_wav, gravar_microfone_wav  # type: ignore[import-not-found]
                    with _tf.TemporaryDirectory() as td:
                        wav_p = _P(td) / "verify_web.wav"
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
                token_esperado = os.environ.get("ONIX_MESH_TOKEN", "").strip()
                hdr_token = self.headers.get("X-Onix-Mesh-Token", "").strip()
                token_ok = bool(token_esperado and hdr_token and hmac.compare_digest(hdr_token, token_esperado))
                hmac_ok = False
                if not token_ok:
                    try:
                        try:
                            from skills.mesh_cluster import verificar_pacote_p2p
                        except ImportError:
                            from mesh_cluster import verificar_pacote_p2p  # type: ignore[import-not-found]
                        hmac_ok = verificar_pacote_p2p(dados)
                    except Exception:
                        hmac_ok = False
                if not (token_ok or hmac_ok):
                    self._send_json({"error": "Autenticação Mesh obrigatória (HMAC-SHA256 ou X-Onix-Mesh-Token)."}, code=403)
                    return
                texto = str(dados.get("text", "")).strip()
                res = on_mesh_execute(texto) if on_mesh_execute else on_ask(texto)
                self._send_json(res)
                return

            if rota == "/api/skills/sync":
                token_esperado = os.environ.get("ONIX_MESH_TOKEN", "").strip()
                hdr_token = self.headers.get("X-Onix-Mesh-Token", "").strip()
                autorizado = bool(token_esperado and hdr_token and hmac.compare_digest(hdr_token, token_esperado))
                if not autorizado:
                    try:
                        try:
                            from skills.mesh_cluster import verificar_pacote_p2p
                        except ImportError:
                            from mesh_cluster import verificar_pacote_p2p  # type: ignore[import-not-found]
                        autorizado = verificar_pacote_p2p(dados)
                    except Exception:
                        autorizado = False
                if not autorizado:
                    usr_sync = self._usuario_atual()
                    autorizado = bool(usr_sync and usr_sync.get("role") == "admin")
                if not autorizado:
                    self._send_json({"error": "Sincronização de skills exige autenticação Mesh ou Admin."}, code=403)
                    return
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

    return ThreadingHTTPServer((host, port), OnixHandler)


def self_test() -> bool:
    """Valida criação do servidor, RBAC e bloqueio real HTTP contra VPN/Tor."""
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
        # 1. Acesso direto permitido
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/manifest.json", timeout=3) as resp:
            assert resp.status == 200

        # 2. Acesso simulando rede Tor deve retornar 403
        req_tor = urllib.request.Request(
            f"http://127.0.0.1:{porta}/manifest.json",
            headers={"CF-IPCountry": "T1"},
        )
        try:
            urllib.request.urlopen(req_tor, timeout=3)
            raise AssertionError("Deveria bloquear tráfego Tor com HTTP 403")
        except urllib.error.HTTPError as err:
            assert err.code == 403

        # 3. Acesso simulando proxy/VPN deve retornar 403 e NÃO aceitar XFF não confiável na malha
        req_vpn = urllib.request.Request(
            f"http://127.0.0.1:{porta}/manifest.json",
            headers={"Via": "1.1 vpn-gateway", "X-Forwarded-For": "203.0.113.10, 198.51.100.25"},
        )
        try:
            urllib.request.urlopen(req_vpn, timeout=3)
            raise AssertionError("Deveria bloquear tráfego VPN/Proxy com HTTP 403")
        except urllib.error.HTTPError as err:
            assert err.code == 403
        assert any("127.0.0.1" in c for c in celulas_coletadas)
        assert not any("203.0.113.10" in c for c in celulas_coletadas)

        # 4. /api/mesh/execute sem assinatura HMAC ou token deve retornar 403
        req_mesh = urllib.request.Request(
            f"http://127.0.0.1:{porta}/api/mesh/execute",
            data=b'{"text":"ping"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_mesh, timeout=3)
            raise AssertionError("Deveria exigir autenticação em /api/mesh/execute")
        except urllib.error.HTTPError as err:
            assert err.code == 403
    finally:
        th.join(timeout=3)
        srv.server_close()
    return True


if __name__ == "__main__":
    ok = self_test()
    print("web_ui self_test:", "OK" if ok else "FALHA")
    sys.exit(0 if ok else 1)
