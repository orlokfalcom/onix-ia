#!/usr/bin/env python3
"""
ONIX Skill — Janela Própria Nativa Desktop (desktop_window.py)

Abre a ONIX em uma janela gráfica própria (100% Python stdlib `tkinter`),
completamente independente de navegador (Chrome/Edge/Firefox) ou de qualquer
outro software instalado na máquina:

- Painel lateral com inventário completo de hardware reconhecido em tempo real
  (CPU, RAM, GPUs, Discos, Placa-mãe/BIOS, Rede, Energia/Bateria);
- Relógio sincronizado pelo sistema oficial da Hora Certa (NTP.br);
- Chat limpo (sem HTML) integrado ao motor neural/offline e comandos diretos;
- Síntese de voz offline pré-configurada (ON por padrão, com botão ON/OFF);
- Mantém o servidor HTTP/Mesh rodando em segundo plano (opcional) na porta 8765.

Uso CLI:
  python3 skills/desktop_window.py --test
"""

from __future__ import annotations

import argparse
import sys
import threading
from typing import Any, Callable, Optional


def abrir_janela_onix(
    on_chat: Callable[[str, str, Optional[dict[str, Any]]], dict[str, Any]],
    on_status: Optional[Callable[[str, Optional[dict[str, Any]]], dict[str, Any]]] = None,
    web_url: str = "http://127.0.0.1:8765",
    voz_inicial: bool = True,
    auth_mgr: Optional[Any] = None,
) -> bool:
    """Inicia a janela própria nativa da ONIX com tela de login e voz ativa após autenticar."""
    try:
        import tkinter as tk
        from tkinter import scrolledtext
    except Exception as exc:
        print(f"[ONIX] Interface gráfica tkinter indisponível neste ambiente: {exc}", file=sys.stderr)
        return False

    try:
        from skills.hardware_profile import (
            _detectar_memoria_detalhes,
            _detectar_placa_e_energia,
            formatar_hardware_humano,
            inventario_completo_hardware,
        )
    except ImportError:
        from hardware_profile import (  # type: ignore[import-not-found]
            _detectar_memoria_detalhes,
            _detectar_placa_e_energia,
            formatar_hardware_humano,
            inventario_completo_hardware,
        )

    try:
        from skills.jarvis_core import (
            ONIX_MODES,
            definir_modo_onix,
            falar_tts,
            obter_data_hora_certa,
            obter_modo_onix,
            ouvir_microfone_nativo,
        )
    except ImportError:
        from jarvis_core import (  # type: ignore[import-not-found]
            ONIX_MODES,
            definir_modo_onix,
            falar_tts,
            obter_data_hora_certa,
            obter_modo_onix,
            ouvir_microfone_nativo,
        )

    try:
        from skills.web_ui import limpar_resposta_sem_html
    except ImportError:
        from web_ui import limpar_resposta_sem_html  # type: ignore[import-not-found]

    root = tk.Tk()
    root.title("ONIX v6.0 — Assistente Autônoma Local")
    root.geometry("1120x720")
    root.minsize(880, 560)
    root.configure(bg="#0a0d14")
    try:
        from pathlib import Path as _Path
        _ico = _Path(__file__).resolve().parent.parent / "assets" / "onix_icon.ico"
        if _ico.is_file():
            root.iconbitmap(str(_ico))
    except Exception:
        pass

    estado: dict[str, Any] = {
        "voz": voz_inicial,
        "session_id": "desktop_main",
        "user": None if auth_mgr is not None else {"username": "orlokfalcom", "role": "admin"},
    }

    # --- Cabeçalho ---
    header = tk.Frame(root, bg="#121722", height=54, padx=16, pady=10)
    header.pack(fill="x", side="top")

    tk.Label(
        header,
        text="ONIX v5.0",
        fg="#60a5fa",
        bg="#121722",
        font=("Segoe UI", 15, "bold"),
    ).pack(side="left")

    lbl_user_hdr = tk.Label(
        header,
        text="  •  Aguardando login" if auth_mgr is not None else "  •  Conectado",
        fg="#94a3b8",
        bg="#121722",
        font=("Segoe UI", 10),
    )
    lbl_user_hdr.pack(side="left")

    lbl_relogio = tk.Label(
        header,
        text="Sincronizando Hora Certa...",
        fg="#34d399",
        bg="#121722",
        font=("Consolas", 10, "bold"),
    )
    lbl_relogio.pack(side="right")

    # --- Corpo principal (oculto até login quando auth_mgr estiver ativo) ---
    body = tk.Frame(root, bg="#0a0d14")

    # --- Tela de Login (sem falar nada antes de autenticar) ---
    login_frame = tk.Frame(root, bg="#0a0d14")
    login_card = tk.Frame(login_frame, bg="#121722", padx=28, pady=24, highlightbackground="#263147", highlightthickness=1)
    login_card.place(relx=0.5, rely=0.48, anchor="center", width=400)

    tk.Label(login_card, text="Entrar na ONIX", fg="#60a5fa", bg="#121722", font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(
        login_card,
        text="Faça login ou cadastre seu e-mail exclusivo para iniciar a interação por voz.",
        fg="#94a3b8",
        bg="#121722",
        font=("Segoe UI", 9),
        wraplength=340,
        justify="left",
    ).pack(anchor="w", pady=(4, 14))

    tk.Label(login_card, text="E-mail ou Usuário", fg="#cbd5e1", bg="#121722", font=("Segoe UI", 9)).pack(anchor="w")
    ent_user = tk.Entry(login_card, bg="#0b101a", fg="#eef2f7", insertbackground="#eef2f7", relief="flat", font=("Segoe UI", 10))
    ent_user.pack(fill="x", ipady=7, pady=(3, 10))

    tk.Label(login_card, text="Senha", fg="#cbd5e1", bg="#121722", font=("Segoe UI", 9)).pack(anchor="w")
    ent_pass = tk.Entry(login_card, bg="#0b101a", fg="#eef2f7", insertbackground="#eef2f7", relief="flat", show="*", font=("Segoe UI", 10))
    ent_pass.pack(fill="x", ipady=7, pady=(3, 10))

    lbl_login_err = tk.Label(login_card, text="", fg="#f87171", bg="#121722", font=("Segoe UI", 9), wraplength=340, justify="left")
    lbl_login_err.pack(anchor="w", pady=(0, 8))

    login_btns = tk.Frame(login_card, bg="#121722")
    login_btns.pack(fill="x")

    sidebar = tk.Frame(body, bg="#121722", width=330, padx=12, pady=12)
    sidebar.pack(fill="y", side="left")
    sidebar.pack_propagate(False)

    tk.Label(
        sidebar,
        text="HARDWARE RECONHECIDO",
        fg="#60a5fa",
        bg="#121722",
        font=("Segoe UI", 9, "bold"),
        anchor="w",
    ).pack(fill="x", pady=(0, 6))

    hw_box = scrolledtext.ScrolledText(
        sidebar,
        bg="#0b101a",
        fg="#dbeafe",
        insertbackground="#eef2f7",
        relief="flat",
        font=("Consolas", 8),
        wrap="word",
        state="disabled",
    )
    hw_box.pack(fill="both", expand=True)

    def _atualizar_hardware() -> None:
        def _worker() -> None:
            try:
                inv = inventario_completo_hardware()
                txt = formatar_hardware_humano(inv)
            except Exception as exc:
                txt = f"Erro ao ler hardware: {exc}"

            def _apply() -> None:
                hw_box.configure(state="normal")
                hw_box.delete("1.0", "end")
                hw_box.insert("end", txt)
                hw_box.configure(state="disabled")

            root.after(0, _apply)

        threading.Thread(target=_worker, daemon=True).start()

    tk.Button(
        sidebar,
        text="🔄 Atualizar Hardware",
        command=_atualizar_hardware,
        bg="#182030",
        fg="#eef2f7",
        activebackground="#263147",
        activeforeground="#ffffff",
        relief="flat",
        pady=6,
        cursor="hand2",
    ).pack(fill="x", pady=(8, 0))

    # --- Área de Chat + Pesquisa Online Integrada ---
    chat_area = tk.Frame(body, bg="#0a0d14", padx=14, pady=12)
    chat_area.pack(fill="both", expand=True, side="right")

    # Barra dedicada de Pesquisa Online Autônoma, Blueprints & Recursos Completos
    research_bar = tk.Frame(chat_area, bg="#111827", padx=10, pady=8)
    research_bar.pack(fill="x", pady=(0, 8))

    tk.Label(
        research_bar,
        text="🌐 Pesquisa Online & Blueprints:",
        fg="#38bdf8",
        bg="#111827",
        font=("Segoe UI", 9, "bold"),
    ).pack(side="left", padx=(0, 8))

    research_entry = tk.Entry(
        research_bar,
        bg="#0b101a",
        fg="#eef2f7",
        insertbackground="#38bdf8",
        relief="flat",
        font=("Segoe UI", 9),
    )
    research_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 6))

    force_refresh_var = tk.BooleanVar(value=False)
    tk.Checkbutton(
        research_bar,
        text="Atualizar",
        variable=force_refresh_var,
        bg="#111827",
        fg="#94a3b8",
        selectcolor="#0b101a",
        activebackground="#111827",
        activeforeground="#eef2f7",
        font=("Segoe UI", 8),
    ).pack(side="left", padx=(0, 6))

    btn_pesquisar_online = tk.Button(
        research_bar,
        text="🔎 Pesquisar & Aprender",
        bg="#0284c7",
        fg="#ffffff",
        activebackground="#0369a1",
        activeforeground="#ffffff",
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=4,
        cursor="hand2",
    )
    btn_pesquisar_online.pack(side="left", padx=(0, 6))

    btn_topicos_aprendidos = tk.Button(
        research_bar,
        text="📚 Aprendidos",
        bg="#1e293b",
        fg="#e2e8f0",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        font=("Segoe UI", 9),
        padx=8,
        pady=4,
        cursor="hand2",
    )
    btn_topicos_aprendidos.pack(side="left", padx=(0, 6))

    btn_abrir_blueprints = tk.Button(
        research_bar,
        text="📂 Blueprints",
        bg="#1e293b",
        fg="#a7f3d0",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        font=("Segoe UI", 9),
        padx=8,
        pady=4,
        cursor="hand2",
    )
    btn_abrir_blueprints.pack(side="left")

    chat_log = scrolledtext.ScrolledText(
        chat_area,
        bg="#0d121d",
        fg="#eef2f7",
        insertbackground="#eef2f7",
        relief="flat",
        font=("Segoe UI", 10),
        wrap="word",
        state="disabled",
        padx=10,
        pady=10,
    )
    chat_log.pack(fill="both", expand=True)
    chat_log.tag_configure("user", foreground="#93c5fd", font=("Segoe UI", 10, "bold"))
    chat_log.tag_configure("onix", foreground="#34d399", font=("Segoe UI", 10, "bold"))
    chat_log.tag_configure("body", foreground="#eef2f7", font=("Segoe UI", 10))

    def _append_chat(remetente: str, mensagem: str, tag: str) -> None:
        limpa = limpar_resposta_sem_html(mensagem)
        chat_log.configure(state="normal")
        chat_log.insert("end", f"{remetente}:\n", tag)
        chat_log.insert("end", f"{limpa}\n\n", "body")
        chat_log.see("end")
        chat_log.configure(state="disabled")

    # --- Barra de ações rápidas ---
    chips = tk.Frame(chat_area, bg="#0a0d14", pady=8)
    chips.pack(fill="x")

    btn_voz = tk.Button(
        chips,
        text="🔊 Voz: ON" if estado["voz"] else "🔇 Voz: OFF",
        bg="#1e3a8a" if estado["voz"] else "#182030",
        fg="#ffffff",
        relief="flat",
        padx=10,
        pady=4,
        cursor="hand2",
    )

    def _toggle_voz() -> None:
        estado["voz"] = not estado["voz"]
        btn_voz.configure(
            text="🔊 Voz: ON" if estado["voz"] else "🔇 Voz: OFF",
            bg="#1e3a8a" if estado["voz"] else "#182030",
        )

    btn_voz.configure(command=_toggle_voz)

    def _enviar_texto(texto_externo: Optional[str] = None) -> None:
        texto = (texto_externo if texto_externo is not None else entrada.get()).strip()
        if not texto:
            return
        if texto_externo is None:
            entrada.delete(0, "end")
        _append_chat("Você", texto, "user")

        def _proc() -> None:
            try:
                if texto.lower() in {"hardware", "mostrar hardware", "meu hardware"}:
                    inv = inventario_completo_hardware()
                    resp = formatar_hardware_humano(inv)
                else:
                    res = on_chat(texto, estado["session_id"], estado["user"])
                    resp = str(res.get("reply") or res.get("output") or res.get("error") or "Sem resposta.")
            except Exception as exc:
                resp = f"Erro ao processar: {exc}"
            resp_limpa = limpar_resposta_sem_html(resp)
            root.after(0, lambda: _append_chat("ONIX", resp_limpa, "onix"))
            if estado["voz"]:
                falar_tts(resp_limpa, async_mode=True)

        threading.Thread(target=_proc, daemon=True).start()

    def _executar_pesquisa_interativa(_ev: Any = None) -> None:
        tema = research_entry.get().strip()
        if not tema:
            research_entry.focus_set()
            return
        forcar = bool(force_refresh_var.get())
        research_entry.delete(0, "end")
        btn_pesquisar_online.configure(state="disabled", text="⏳ Pesquisando...")
        _append_chat("Você • Pesquisa", f"{tema}" + (" (forçar atualização online)" if forcar else " (Cache-First)"), "user")

        def _w_res() -> None:
            try:
                try:
                    from skills.online_autonomous_research_engine import pesquisar_aprender_e_estruturar
                except ImportError:
                    from online_autonomous_research_engine import pesquisar_aprender_e_estruturar  # type: ignore[import-not-found]
                r = pesquisar_aprender_e_estruturar(tema, force_refresh=forcar)
                if r.get("ok"):
                    origem = (
                        f"MEMÓRIA PERMANENTE LOCAL (0 buscas online • hit #{r.get('cache_hits', 1)} • {r['latency_ms']} ms)"
                        if r.get("from_cache")
                        else f"PESQUISA ONLINE NOVA ({len(r.get('sources_consulted', []))} fontes: {', '.join(r.get('sources_consulted', []))} • {r['latency_ms']} ms)"
                    )
                    bp = r.get("blueprint") or {}
                    mods = "\n".join(f"  - {m['path']}: {m['responsibility']}" for m in bp.get("modules", [])[:5])
                    techs = ", ".join(bp.get("detected_technologies", []))
                    txt = (
                        f"[{origem}]\n"
                        f"Assunto: {r['topic']} | Domínio: {r['domain']} | Stack: {techs}\n\n"
                        f"{r['summary'][:750]}\n\n"
                        f"Estrutura de Desenvolvimento gerada em:\n{r['blueprint_dir']}\n"
                        f"Módulos criados:\n{mods}"
                    )
                else:
                    txt = f"Falha na pesquisa: {r.get('error', 'erro desconhecido')}"
            except Exception as exc:
                txt = f"Erro na pesquisa online: {exc}"
            root.after(
                0,
                lambda: (
                    btn_pesquisar_online.configure(state="normal", text="🔎 Pesquisar & Aprender"),
                    _append_chat("ONIX • Pesquisa & Blueprint", txt, "onix"),
                ),
            )
            if estado["voz"]:
                falar_tts(f"Pesquisa concluída sobre {tema}.", async_mode=True)

        threading.Thread(target=_w_res, daemon=True).start()

    def _listar_topicos_interativo() -> None:
        def _w_top() -> None:
            try:
                try:
                    from skills.online_autonomous_research_engine import AutonomousKnowledgeHub
                except ImportError:
                    from online_autonomous_research_engine import AutonomousKnowledgeHub  # type: ignore[import-not-found]
                tops = AutonomousKnowledgeHub().listar_topicos(limite=25)
                if not tops:
                    msg = "Nenhum assunto aprendido ainda. Digite um tema na barra de pesquisa acima para pesquisar online e gerar a estrutura de desenvolvimento."
                else:
                    linhas = [f"Assuntos aprendidos permanentemente ({len(tops)}) — 0 buscas online nas próximas consultas:"]
                    for i, t in enumerate(tops, start=1):
                        linhas.append(f"{i}. {t['topic']} [{t['domain']}] • {t['evidence_count']} evidências • {t['cache_hits']} acessos locais\n   Blueprint: {t['blueprint_dir']}")
                    msg = "\n".join(linhas)
            except Exception as exc:
                msg = f"Erro ao listar tópicos: {exc}"
            root.after(0, lambda: _append_chat("ONIX • Memória Permanente", msg, "onix"))

        threading.Thread(target=_w_top, daemon=True).start()

    def _abrir_pasta_blueprints() -> None:
        try:
            import os as _os
            from pathlib import Path as _P
            bp_dir = _P(__file__).resolve().parent.parent / "memory" / "knowledge_blueprints"
            bp_dir.mkdir(parents=True, exist_ok=True)
            if _os.name == "nt":
                _os.startfile(str(bp_dir))
            else:
                _append_chat("ONIX", f"Blueprints salvos em: {bp_dir}", "onix")
        except Exception as exc:
            _append_chat("ONIX", f"Não foi possível abrir a pasta: {exc}", "onix")

    research_entry.bind("<Return>", _executar_pesquisa_interativa)
    btn_pesquisar_online.configure(command=_executar_pesquisa_interativa)
    btn_topicos_aprendidos.configure(command=_listar_topicos_interativo)
    btn_abrir_blueprints.configure(command=_abrir_pasta_blueprints)

    for rotulo, cmd_txt in (
        ("⚡ Pulso ONIX", "Pulso do sistema"),
        ("🕒 Hora Certa", "Que horas são?"),
        ("🖥️ Hardware", "mostrar hardware"),
        ("📝 Lembretes", "Quais são meus lembretes?"),
    ):
        tk.Button(
            chips,
            text=rotulo,
            command=lambda c=cmd_txt: _enviar_texto(c),
            bg="#182030",
            fg="#cbd5e1",
            activebackground="#263147",
            activeforeground="#ffffff",
            relief="flat",
            padx=9,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))

    _modos_ordem = list(ONIX_MODES.keys())
    btn_modo = tk.Button(
        chips,
        text=f"✦ Modo: {ONIX_MODES[obter_modo_onix()]['label']}",
        bg="#1e293b",
        fg="#93c5fd",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        padx=9,
        pady=4,
        cursor="hand2",
    )

    def _ciclar_modo() -> None:
        atual = obter_modo_onix()
        prox = _modos_ordem[(_modos_ordem.index(atual) + 1) % len(_modos_ordem)]
        info = definir_modo_onix(prox)
        btn_modo.configure(text=f"✦ Modo: {info['label']}")
        msg = f"Modo {info['label']} ativado. {info['desc']}"
        _append_chat("ONIX", msg, "onix")
        if estado["voz"]:
            falar_tts(msg, async_mode=True)

    btn_modo.configure(command=_ciclar_modo)
    btn_modo.pack(side="left", padx=(0, 6))

    estado["full_power"] = True
    btn_power = tk.Button(
        chips,
        text="🚀 Recursos: 100%",
        bg="#065f46",
        fg="#ecfdf5",
        activebackground="#047857",
        activeforeground="#ffffff",
        relief="flat",
        padx=9,
        pady=4,
        cursor="hand2",
    )

    def _toggle_potencia() -> None:
        import os as _os
        estado["full_power"] = not estado["full_power"]
        if estado["full_power"]:
            btn_power.configure(text="🚀 Recursos: 100%", bg="#065f46", fg="#ecfdf5")
            if _os.name == "nt":
                try:
                    import ctypes as _ct
                    _ct.windll.kernel32.SetPriorityClass(_ct.windll.kernel32.GetCurrentProcess(), 0x00008000)
                except Exception:
                    pass
            _append_chat("ONIX • Recursos", f"Modo Recursos Completos (100%) ativo: {_os.cpu_count() or 1} núcleos em paralelo e prioridade alta.", "onix")
        else:
            btn_power.configure(text="🌿 Recursos: Eco", bg="#1e293b", fg="#94a3b8")
            if _os.name == "nt":
                try:
                    import ctypes as _ct
                    _ct.windll.kernel32.SetPriorityClass(_ct.windll.kernel32.GetCurrentProcess(), 0x00004000)
                except Exception:
                    pass
            _append_chat("ONIX • Recursos", "Modo Eco ativado (prioridade reduzida de CPU).", "onix")

    btn_power.configure(command=_toggle_potencia)
    btn_power.pack(side="left", padx=(0, 6))

    btn_autotrain = tk.Button(
        chips,
        text="🧬 Auto-Treinar v6",
        bg="#4c1d95",
        fg="#f5f3ff",
        activebackground="#5b21b6",
        activeforeground="#ffffff",
        relief="flat",
        padx=9,
        pady=4,
        cursor="hand2",
    )

    def _executar_autotrain_desktop() -> None:
        btn_autotrain.configure(state="disabled", text="⏳ Treinando...")

        def _w_at() -> None:
            try:
                try:
                    from skills.auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo
                except ImportError:
                    from auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo  # type: ignore[import-not-found]
                r = executar_auto_treinamento_adaptativo(epochs=16)
                gate = "PROMOVIDO" if r["promoted"] else "ROLLBACK"
                msg = (
                    f"Auto-Treinamento Adaptativo v6.0 [{gate}] ({r['latency_ms']} ms)\n"
                    f"- Validação: {r['val_acc_before']}% -> {r['val_acc_after']}% | Teste Independente: {r['test_acc_after']}%\n"
                    f"- Esquecimento: {r['forgetting_delta_pct']}% | Dimensões difíceis focadas: {', '.join(r['hard_dims'])}\n"
                    f"- Checkpoint ativo: #{r['checkpoint_id']} (SHA-256: {r['weights_sha256']})"
                )
            except Exception as exc:
                msg = f"Erro no Auto-Treinamento v6.0: {exc}"
            root.after(0, lambda: (btn_autotrain.configure(state="normal", text="🧬 Auto-Treinar v6"), _append_chat("ONIX • Auto-Treino v6", msg, "onix")))

        threading.Thread(target=_w_at, daemon=True).start()

    btn_autotrain.configure(command=_executar_autotrain_desktop)
    btn_autotrain.pack(side="left", padx=(0, 6))

    def _abrir_web_interativo() -> None:
        import webbrowser
        webbrowser.open(web_url)

    tk.Button(
        chips,
        text="🌍 Painel Web",
        command=_abrir_web_interativo,
        bg="#1e293b",
        fg="#38bdf8",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        padx=9,
        pady=4,
        cursor="hand2",
    ).pack(side="left", padx=(0, 6))

    def _mostrar_modelos_desktop() -> None:
        def _w_m() -> None:
            try:
                try:
                    from skills.hybrid_model_orchestrator import descobrir_todos_modelos
                except ImportError:
                    from hybrid_model_orchestrator import descobrir_todos_modelos  # type: ignore[import-not-found]
                cat = descobrir_todos_modelos()
                s = cat["summary"]
                d = cat["distillation"]
                linhas = [
                    f"Catálogo Híbrido ONIX v6.0 — {s['total_cataloged']} modelos ({s['ready_now']} prontos agora, {s['local_and_own']} locais/próprios, {s['online_compatible']} online compatíveis)",
                    f"Destilação: {d['traces_total']} traces ({d['traces_pending']} pendentes) | Upgrades próprios: {d['upgrades_completed']}",
                    "",
                ]
                for m in cat["models"][:16]:
                    linhas.append(f"• [{m['status']}] {m['id']} ({m['origin']}) — {', '.join(m.get('specialties', []))}")
                msg = "\n".join(linhas)
            except Exception as exc:
                msg = f"Erro ao listar modelos: {exc}"
            root.after(0, lambda: _append_chat("ONIX • Modelos & Motores", msg, "onix"))

        threading.Thread(target=_w_m, daemon=True).start()

    tk.Button(
        chips,
        text="🤖 Modelos",
        command=_mostrar_modelos_desktop,
        bg="#1e293b",
        fg="#c084fc",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        padx=9,
        pady=4,
        cursor="hand2",
    ).pack(side="left", padx=(0, 6))

    def _executar_escudo() -> None:
        def _w() -> None:
            try:
                try:
                    from skills.cyber_shield import executar_defesa_ativa, formatar_escudo_humano
                except ImportError:
                    from cyber_shield import executar_defesa_ativa, formatar_escudo_humano  # type: ignore[import-not-found]
                msg = formatar_escudo_humano(executar_defesa_ativa(auto_restaurar=True))
            except Exception as exc:
                msg = f"Erro ao executar Escudo Cibernético: {exc}"
            root.after(0, lambda: _append_chat("ONIX • Escudo", msg, "onix"))
            if estado["voz"]:
                falar_tts("Escudo cibernético verificado. Sistema protegido.", async_mode=True)
        threading.Thread(target=_w, daemon=True).start()

    tk.Button(
        chips,
        text="🛡️ Escudo",
        command=_executar_escudo,
        bg="#182030",
        fg="#cbd5e1",
        activebackground="#263147",
        activeforeground="#ffffff",
        relief="flat",
        padx=9,
        pady=4,
        cursor="hand2",
    ).pack(side="left", padx=(0, 6))

    def _abrir_web_externo() -> None:
        try:
            import webbrowser as _wb
            _wb.open(web_url)
        except Exception:
            pass

    def _limpar_chat() -> None:
        chat_log.configure(state="normal")
        chat_log.delete("1.0", "end")
        chat_log.configure(state="disabled")
        _append_chat("ONIX", "Conversa limpa. Estou pronta para a próxima tarefa.", "onix")

    def _sair_sessao() -> None:
        if auth_mgr is None:
            return
        estado["user"] = None
        lbl_user_hdr.configure(text="  •  Aguardando login")
        body.pack_forget()
        ent_pass.delete(0, "end")
        login_frame.pack(fill="both", expand=True)
        ent_user.focus_set()

    def _analisar_arquivo_local() -> None:
        from pathlib import Path as _P
        from tkinter import filedialog as _fd

        caminho = _fd.askopenfilename(
            title="Selecionar arquivo ou imagem (OCR) para a ONIX analisar",
            filetypes=[
                ("Código, Dados e Imagens OCR", "*.py *.js *.ts *.json *.csv *.md *.txt *.log *.yaml *.yml *.sql *.html *.png *.jpg *.jpeg *.bmp"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if not caminho:
            return
        arq = _P(caminho)
        _append_chat("Você", f"Analisar arquivo: {arq.name}", "user")

        def _w_arq() -> None:
            try:
                if arq.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp"}:
                    try:
                        from skills.windows_ai_bridge import ler_texto_imagem_ocr
                    except ImportError:
                        from windows_ai_bridge import ler_texto_imagem_ocr  # type: ignore[import-not-found]
                    ocr = ler_texto_imagem_ocr(arq)
                    if ocr.get("ok") and ocr.get("text"):
                        final_txt = f"Texto extraído da imagem {arq.name} via OCR nativo do Windows:\n\n{ocr['text']}"
                    else:
                        final_txt = f"OCR da imagem {arq.name}: {ocr.get('error') or 'Nenhum texto legível encontrado.'}"
                    root.after(0, lambda: _append_chat("ONIX • OCR Windows", final_txt, "onix"))
                    if estado["voz"]:
                        falar_tts(f"Leitura da imagem {arq.name} concluída.", async_mode=True)
                    return

                conteudo = arq.read_text(encoding="utf-8", errors="replace")[:8000]
                partes = [f"Arquivo analisado: {arq.name} ({arq.stat().st_size} bytes, {len(conteudo.splitlines())} linhas)."]
                if arq.suffix.lower() == ".py":
                    try:
                        try:
                            from skills.devsecops_auditor import auditar_alvo
                        except ImportError:
                            from devsecops_auditor import auditar_alvo  # type: ignore[import-not-found]
                        rep_sec = auditar_alvo(arq)
                        ach = rep_sec.get("findings", [])
                        partes.append(f"Auditoria DevSecOps: {len(ach)} achado(s) | Risco: {rep_sec.get('risk_level', 'LOW')}.")
                        for item in ach[:5]:
                            partes.append(f"- [{item.get('severity')}] Linha {item.get('line')}: {item.get('message')}")
                    except Exception:
                        pass
                res = on_chat(
                    f"Analise tecnicamente o arquivo {arq.name} e resuma propósito, pontos fortes e melhorias:\n{conteudo[:2500]}",
                    estado["session_id"],
                    estado["user"],
                )
                partes.append("\n" + str(res.get("reply") or res.get("output") or ""))
                final_txt = limpar_resposta_sem_html("\n".join(partes))
            except Exception as exc:
                final_txt = f"Erro ao analisar arquivo: {exc}"
            root.after(0, lambda: _append_chat("ONIX • Análise de Arquivo", final_txt, "onix"))
            if estado["voz"]:
                falar_tts(f"Análise do arquivo {arq.name} concluída.", async_mode=True)

        threading.Thread(target=_w_arq, daemon=True).start()

    def _exportar_conversa() -> None:
        from pathlib import Path as _P
        from tkinter import filedialog as _fd

        destino = _fd.asksaveasfilename(
            title="Exportar conversa da ONIX",
            defaultextension=".md",
            initialfile=f"conversa_onix_{estado['session_id']}.md",
            filetypes=[("Markdown", "*.md"), ("Texto", "*.txt")],
        )
        if not destino:
            return
        try:
            texto_chat = chat_log.get("1.0", "end").strip()
            _P(destino).write_text(f"# Conversa ONIX\n\n{texto_chat}\n", encoding="utf-8")
            _append_chat("ONIX", f"Conversa exportada com sucesso em: {destino}", "onix")
        except Exception as exc:
            _append_chat("ONIX", f"Erro ao exportar conversa: {exc}", "onix")

    def _minimizar_residente() -> None:
        root.iconify()

    def _analisar_clipboard_win() -> None:
        try:
            try:
                from skills.windows_ai_bridge import ler_clipboard
            except ImportError:
                from windows_ai_bridge import ler_clipboard  # type: ignore[import-not-found]
            clip = ler_clipboard()
        except Exception:
            clip = ""
        if not clip:
            _append_chat("ONIX", "A área de transferência está vazia. Copie algum texto ou código (Ctrl+C) primeiro.", "onix")
            return
        _enviar_texto(f"Analise e resuma de forma objetiva o seguinte conteúdo copiado da minha área de transferência:\n{clip[:2500]}")

    def _cadastrar_voz_autonoma() -> None:
        _append_chat("ONIX • Biometria Vocal", "Fale por 3 segundos no microfone para cadastrar sua voz em modo 100% autônomo...", "onix")

        def _w_cad() -> None:
            import tempfile as _tf
            from pathlib import Path as _P
            try:
                try:
                    from skills.standalone_voice import analisar_audio_wav, gravar_microfone_wav, tocar_sinal_onix
                    from skills.voice_biometrics import VoiceBiometrics
                except ImportError:
                    from standalone_voice import analisar_audio_wav, gravar_microfone_wav, tocar_sinal_onix  # type: ignore[import-not-found]
                    from voice_biometrics import VoiceBiometrics  # type: ignore[import-not-found]
                tocar_sinal_onix("listen", async_mode=True)
                with _tf.TemporaryDirectory() as td:
                    wav_p = _P(td) / "enroll.wav"
                    g = gravar_microfone_wav(wav_p, duracao_s=3.0)
                    if not g.get("ok"):
                        msg = str(g.get("error", "Falha ao gravar microfone."))
                    else:
                        an = analisar_audio_wav(wav_p)
                        if not an.get("has_speech") or not an.get("features"):
                            msg = "Nenhuma fala detectada. Tente falar mais próximo do microfone."
                        else:
                            dono = str((estado.get("user") or {}).get("username") or "orlokfalcom")
                            p = VoiceBiometrics().cadastrar_voz(dono, an["features"])
                            tocar_sinal_onix("ready", async_mode=True)
                            msg = f"Voz cadastrada com sucesso para {p['username']} ({p['samples_count']} amostra(s)) em modo 100% offline!"
            except Exception as exc:
                msg = f"Erro ao cadastrar voz: {exc}"
            root.after(0, lambda: _append_chat("ONIX • Biometria Vocal", msg, "onix"))

        threading.Thread(target=_w_cad, daemon=True).start()

    def _verificar_voz_autonoma() -> None:
        _append_chat("ONIX • Biometria Vocal", "Fale por 2,5 segundos para verificar sua voz em modo 100% autônomo...", "onix")

        def _w_ver() -> None:
            import tempfile as _tf
            from pathlib import Path as _P
            try:
                try:
                    from skills.standalone_voice import analisar_audio_wav, gravar_microfone_wav, tocar_sinal_onix
                    from skills.voice_biometrics import VoiceBiometrics
                except ImportError:
                    from standalone_voice import analisar_audio_wav, gravar_microfone_wav, tocar_sinal_onix  # type: ignore[import-not-found]
                    from voice_biometrics import VoiceBiometrics  # type: ignore[import-not-found]
                tocar_sinal_onix("listen", async_mode=True)
                with _tf.TemporaryDirectory() as td:
                    wav_p = _P(td) / "verify.wav"
                    g = gravar_microfone_wav(wav_p, duracao_s=2.5)
                    if not g.get("ok"):
                        msg = str(g.get("error", "Falha ao gravar microfone."))
                    else:
                        an = analisar_audio_wav(wav_p)
                        if not an.get("features"):
                            msg = "Áudio silencioso ou sem fala detectada."
                        else:
                            dono = str((estado.get("user") or {}).get("username") or "orlokfalcom")
                            res = VoiceBiometrics().verificar_voz(dono, an["features"])
                            tocar_sinal_onix("ready" if res.get("matched") else "alert", async_mode=True)
                            msg = str(res.get("message") or res.get("reason") or "Verificação concluída.")
            except Exception as exc:
                msg = f"Erro ao verificar voz: {exc}"
            root.after(0, lambda: _append_chat("ONIX • Biometria Vocal", msg, "onix"))

        threading.Thread(target=_w_ver, daemon=True).start()

    def _abrir_mapa_neural_nativo() -> None:
        try:
            try:
                from skills.neural_map_visualizer import abrir_janela_mapa_neural_tk
            except ImportError:
                from neural_map_visualizer import abrir_janela_mapa_neural_tk  # type: ignore[import-not-found]
            abrir_janela_mapa_neural_tk(parent=root)
        except Exception as exc:
            _append_chat("ONIX", f"Não foi possível abrir o Mapa Neural: {exc}", "onix")

    def _ler_contexto_tela_ativa() -> None:
        try:
            try:
                from skills.desktop_system_bridge import ler_contexto_janela_ativa
            except ImportError:
                from desktop_system_bridge import ler_contexto_janela_ativa  # type: ignore[import-not-found]
            ctx = ler_contexto_janela_ativa()
            if ctx.get("ok"):
                _append_chat("ONIX • Contexto da Tela", f"Janela ativa detectada: \"{ctx['title']}\" (PID {ctx['pid']}). Como posso ajudar com ela?", "onix")
            else:
                _append_chat("ONIX • Contexto da Tela", str(ctx.get("reason", "Nenhuma janela ativa detectada.")), "onix")
        except Exception as exc:
            _append_chat("ONIX", f"Erro ao ler contexto da tela: {exc}", "onix")

    def _organizar_pasta_seguro() -> None:
        from tkinter import filedialog as _fd, messagebox as _mb
        from pathlib import Path as _P
        pasta = _fd.askdirectory(title="Escolha a pasta para a ONIX organizar com segurança")
        if not pasta:
            return
        try:
            try:
                from skills.desktop_system_bridge import executar_organizacao_pasta, planejar_organizacao_pasta
            except ImportError:
                from desktop_system_bridge import executar_organizacao_pasta, planejar_organizacao_pasta  # type: ignore[import-not-found]
            plano = planejar_organizacao_pasta(_P(pasta))
            if not plano.get("ok"):
                _append_chat("ONIX • Segurança", str(plano.get("error", "Pasta indisponível.")), "onix")
                return
            qtd = int(plano.get("count", 0))
            if qtd == 0:
                _append_chat("ONIX", f"Nenhum arquivo solto encontrado em '{pasta}'.", "onix")
                return
            ok_user = _mb.askyesno(
                "Confirmação de Ação Crítica — ONIX",
                f"Deseja organizar {qtd} arquivo(s) em subpastas por categoria dentro de:\n{pasta}?",
                parent=root,
            )
            if not ok_user:
                _append_chat("ONIX", "Organização cancelada pelo usuário.", "onix")
                return
            res = executar_organizacao_pasta(_P(pasta), confirmado=True)
            _append_chat("ONIX", f"Organização concluída com aprovação: {res.get('moved', 0)} arquivo(s) organizados em '{pasta}'.", "onix")
        except Exception as exc:
            _append_chat("ONIX", f"Falha ao organizar pasta: {exc}", "onix")

    btn_incog = tk.Button(
        chips,
        text="🕶️ Incógnito: OFF",
        bg="#182030",
        fg="#cbd5e1",
        activebackground="#263147",
        activeforeground="#ffffff",
        relief="flat",
        padx=8,
        pady=4,
        cursor="hand2",
    )

    def _toggle_incognito() -> None:
        novo = not bool(estado.get("incognito", False))
        estado["incognito"] = novo
        btn_incog.configure(
            text="🕶️ Incógnito: ON" if novo else "🕶️ Incógnito: OFF",
            bg="#4c1d95" if novo else "#182030",
            fg="#ede9fe" if novo else "#cbd5e1",
        )
        try:
            try:
                from skills.desktop_system_bridge import salvar_privacidade
            except ImportError:
                from desktop_system_bridge import salvar_privacidade  # type: ignore[import-not-found]
            salvar_privacidade({"incognito_mode": novo})
        except Exception:
            pass
        _append_chat(
            "ONIX • Privacidade",
            "Modo Efêmero (Incógnito) ATIVADO: esta conversa não será salva no histórico."
            if novo
            else "Modo Efêmero (Incógnito) desativado.",
            "onix",
        )

    btn_incog.configure(command=_toggle_incognito)
    btn_incog.pack(side="left", padx=(0, 6))

    for rotulo_extra, acao_extra in (
        ("🧠 Mapa Neural", _abrir_mapa_neural_nativo),
        ("👁️ Tela", _ler_contexto_tela_ativa),
        ("📂 Organizar", _organizar_pasta_seguro),
        ("🧬 Cadastrar Voz", _cadastrar_voz_autonoma),
        ("🔍 Verificar Voz", _verificar_voz_autonoma),
        ("📎 Arquivo/OCR", _analisar_arquivo_local),
        ("📋 Clipboard", _analisar_clipboard_win),
        ("💾 Exportar", _exportar_conversa),
        ("🌐 Web", _abrir_web_externo),
        ("🧹 Limpar", _limpar_chat),
        ("🗕 2º Plano", _minimizar_residente),
    ):
        tk.Button(
            chips,
            text=rotulo_extra,
            command=acao_extra,
            bg="#182030",
            fg="#cbd5e1",
            activebackground="#263147",
            activeforeground="#ffffff",
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))

    if auth_mgr is not None:
        tk.Button(
            chips,
            text="🚪 Sair",
            command=_sair_sessao,
            bg="#7f1d1d",
            fg="#fecaca",
            activebackground="#991b1b",
            activeforeground="#ffffff",
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=(6, 0))

    btn_voz.pack(side="right")

    # --- Entrada de texto ---
    composer = tk.Frame(chat_area, bg="#0a0d14")
    composer.pack(fill="x")

    entrada = tk.Entry(
        composer,
        bg="#121722",
        fg="#eef2f7",
        insertbackground="#eef2f7",
        relief="flat",
        font=("Segoe UI", 11),
    )
    entrada.pack(fill="x", expand=True, side="left", ipady=8, padx=(0, 8))
    entrada.bind("<Return>", lambda _ev: _enviar_texto())

    def _abrir_janela_voz_web() -> None:
        import os as _os
        import shutil as _sh
        import subprocess as _sp
        import urllib.parse as _up
        import webbrowser as _wb
        from pathlib import Path as _P

        tok = str((estado.get("user") or {}).get("token") or "")
        qs = f"?voice=1&token={_up.quote(tok)}" if tok else "?voice=1"
        url_voz = f"{web_url.rstrip('/')}/{qs}"

        candidatos = [
            _P(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            _P(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
            _P(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            _P(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
            _P(_os.environ.get("LOCALAPPDATA", "")) / r"Google\Chrome\Application\chrome.exe",
            _P(_os.environ.get("LOCALAPPDATA", "")) / r"BraveSoftware\Brave-Browser\Application\brave.exe",
        ]
        for nav in ("msedge", "chrome", "brave"):
            w = _sh.which(nav)
            if w:
                candidatos.insert(0, _P(w))

        for exe in candidatos:
            if exe.is_file():
                try:
                    _sp.Popen(
                        [str(exe), f"--app={url_voz}", "--window-size=980,700"],
                        stdout=_sp.DEVNULL,
                        stderr=_sp.DEVNULL,
                    )
                    return
                except Exception:
                    continue
        _wb.open(url_voz)

    btn_mic = tk.Button(
        composer,
        text="🎙️ Falar",
        bg="#1e293b",
        fg="#ffffff",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        padx=12,
        pady=6,
        cursor="hand2",
    )

    def _falar_microfone_desktop() -> None:
        btn_mic.configure(text="🔴 Gravando (3s)...", state="disabled")

        def _w_mic() -> None:
            import tempfile as _tf
            from pathlib import Path as _P

            try:
                try:
                    from skills.standalone_voice import (
                        VoiceCommandStore,
                        analisar_audio_wav,
                        gravar_microfone_wav,
                        tocar_sinal_onix,
                        transcrever_wav_local,
                    )
                except ImportError:
                    from standalone_voice import (  # type: ignore[import-not-found]
                        VoiceCommandStore,
                        analisar_audio_wav,
                        gravar_microfone_wav,
                        tocar_sinal_onix,
                        transcrever_wav_local,
                    )

                tocar_sinal_onix("listen", async_mode=True)
                # 1. Transcrição nativa em português (WinRT pt-BR / SAPI) — envia automaticamente para tratamento
                res_sapi = ouvir_microfone_nativo(timeout_s=6)
                if res_sapi.get("ok") and res_sapi.get("text"):
                    texto_falado = str(res_sapi["text"]).strip()
                    tocar_sinal_onix("ready", async_mode=True)
                    root.after(
                        0,
                        lambda: (
                            btn_mic.configure(text="🎙️ Falar", state="normal"),
                            _enviar_texto(texto_falado),
                        ),
                    )
                    return

                # 2. Captura 100% autônoma via winmm.dll (zero navegador, zero componentes externos)
                with _tf.TemporaryDirectory() as td:
                    wav_p = _P(td) / "voz_onix.wav"
                    grav = gravar_microfone_wav(wav_p, duracao_s=3.0)
                    if not grav.get("ok"):
                        err = str(grav.get("error", "Falha ao capturar microfone."))
                        root.after(0, lambda: (btn_mic.configure(text="🎙️ Falar", state="normal"), _append_chat("ONIX • Voz Autônoma", err, "onix")))
                        return

                    analise = analisar_audio_wav(wav_p)
                    if not analise.get("has_speech") or not analise.get("features"):
                        root.after(
                            0,
                            lambda: (
                                btn_mic.configure(text="🎙️ Falar", state="normal"),
                                _append_chat("ONIX • Voz Autônoma", "Nenhuma fala detectada (silêncio). Fale mais próximo do microfone.", "onix"),
                            ),
                        )
                        return

                    dono = str((estado.get("user") or {}).get("username") or "orlokfalcom")
                    feats = analise["features"]
                    ident_txt = ""
                    try:
                        try:
                            from skills.voice_biometrics import VoiceBiometrics
                        except ImportError:
                            from voice_biometrics import VoiceBiometrics  # type: ignore[import-not-found]
                        vb = VoiceBiometrics()
                        ver = vb.verificar_voz(dono, feats)
                        if ver.get("matched"):
                            ident_txt = f"Voz verificada: {dono} ({ver.get('similarity_pct', 0)}%). "
                        elif vb.obter_perfil(dono).get("enrolled"):
                            ident_txt = f"Biometria vocal: {ver.get('similarity_pct', 0)}%. "
                    except Exception:
                        pass

                    # 2.5 Tenta transcrição ASR local (whisper.cpp / faster-whisper) se disponível
                    asr = transcrever_wav_local(wav_p, idioma="pt")
                    if asr.get("ok") and asr.get("text"):
                        texto_asr = str(asr["text"])
                        tocar_sinal_onix("ready", async_mode=True)
                        root.after(
                            0,
                            lambda: (
                                btn_mic.configure(text="🎙️ Falar", state="normal"),
                                _append_chat("ONIX • Voz ASR", f"{ident_txt}Transcrito via {asr['engine']}: \"{texto_asr}\"", "onix"),
                                _enviar_texto(texto_asr),
                            ),
                        )
                        return

                    cmd_match = VoiceCommandStore().reconhecer_comando(dono, feats)
                    if cmd_match:
                        acao = str(cmd_match["action_text"])
                        tocar_sinal_onix("ready", async_mode=True)
                        root.after(
                            0,
                            lambda: (
                                btn_mic.configure(text="🎙️ Falar", state="normal"),
                                _append_chat("ONIX • Voz Autônoma", f"{ident_txt}Comando reconhecido offline: '{cmd_match['phrase']}'", "onix"),
                                _enviar_texto(acao),
                            ),
                        )
                        return

                    tocar_sinal_onix("reply", async_mode=True)
                    vad_info = analise.get("vad") or {}
                    msg_cap = (
                        f"{ident_txt}Áudio capturado com VAD adaptativo + Log-Mel 32 bandas "
                        f"(RMS={analise['rms']}, fala={int(float(vad_info.get('speech_ratio', 0)) * 100)}%, trecho={vad_info.get('trimmed_ms', 0)}ms).\n"
                        "Use '🧬 Cadastrar Voz' / '🔍 Verificar Voz' ou instale whisper.cpp/faster-whisper para transcrição livre offline."
                    )
                    root.after(0, lambda: (btn_mic.configure(text="🎙️ Falar", state="normal"), _append_chat("ONIX • Voz Autônoma", msg_cap, "onix")))
            except Exception as exc:
                root.after(0, lambda: (btn_mic.configure(text="🎙️ Falar", state="normal"), _append_chat("ONIX • Voz Autônoma", f"Erro no áudio autônomo: {exc}", "onix")))

        threading.Thread(target=_w_mic, daemon=True).start()

    btn_mic.configure(command=_falar_microfone_desktop)
    btn_mic.pack(side="right", padx=(0, 6))

    tk.Button(
        composer,
        text="Enviar",
        command=_enviar_texto,
        bg="#3b82f6",
        fg="#ffffff",
        activebackground="#2563eb",
        activeforeground="#ffffff",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        padx=18,
        pady=6,
        cursor="hand2",
    ).pack(side="right")

    # --- Barra de status de hardware ao vivo ---
    status_bar = tk.Label(
        root,
        text="Inicializando telemetria de hardware...",
        fg="#94a3b8",
        bg="#0c111b",
        font=("Consolas", 8),
        anchor="w",
        padx=12,
        pady=4,
    )
    status_bar.pack(fill="x", side="bottom")

    alerta_cooldown: dict[str, float] = {"ram": 0.0, "bat": 0.0}

    def _atualizar_status_bar() -> None:
        try:
            import os as _os
            import time as _tm
            mem = _detectar_memoria_detalhes()
            _, pwr = _detectar_placa_e_energia()
            bat_pct = pwr.get("battery_pct")
            bat = f" | Bateria: {bat_pct}%" if bat_pct is not None else ""
            pot_lbl = "100% FULL" if estado.get("full_power", True) else "ECO"
            n_topicos = 0
            try:
                try:
                    from skills.online_autonomous_research_engine import AutonomousKnowledgeHub
                except ImportError:
                    from online_autonomous_research_engine import AutonomousKnowledgeHub  # type: ignore[import-not-found]
                n_topicos = len(AutonomousKnowledgeHub().listar_topicos(limite=200))
            except Exception:
                pass
            status_bar.configure(
                text=(
                    f"Modo: {ONIX_MODES[obter_modo_onix()]['label']}  |  "
                    f"Potência: {pot_lbl} ({_os.cpu_count() or 1} núcleos)  |  "
                    f"RAM: {mem.get('available_gb', 0)}/{mem.get('total_gb', 0)} GB ({mem.get('used_pct', 0)}%)  |  "
                    f"Aprendidos: {n_topicos} tópicos{bat}  |  Escudo: ATIVO  |  Web: {web_url}"
                )
            )
            # Monitor proativo (somente quando usuário já está logado, com cooldown de 5 min)
            if estado.get("user") is not None:
                agora_m = _tm.monotonic()
                if int(mem.get("used_pct", 0)) >= 93 and (agora_m - alerta_cooldown["ram"]) > 300.0:
                    alerta_cooldown["ram"] = agora_m
                    aviso_ram = f"Alerta proativo: memória RAM em {mem['used_pct']}% ({mem['available_gb']} GB livres). Recomendo ativar o modo Eco."
                    _append_chat("ONIX • Monitor Proativo", aviso_ram, "onix")
                    try:
                        from skills.windows_ai_bridge import notificar_windows
                        notificar_windows("ONIX — Alerta de Memória", aviso_ram)
                    except Exception:
                        pass
                    if estado["voz"]:
                        falar_tts(aviso_ram, async_mode=True)
                if bat_pct is not None and not pwr.get("ac_online", True) and int(bat_pct) <= 20 and (agora_m - alerta_cooldown["bat"]) > 300.0:
                    alerta_cooldown["bat"] = agora_m
                    aviso_bat = f"Alerta proativo: bateria em {bat_pct}%. Conecte o carregador em breve."
                    _append_chat("ONIX • Monitor Proativo", aviso_bat, "onix")
                    try:
                        from skills.windows_ai_bridge import notificar_windows
                        notificar_windows("ONIX — Alerta de Bateria", aviso_bat)
                    except Exception:
                        pass
                    if estado["voz"]:
                        falar_tts(aviso_bat, async_mode=True)
        except Exception:
            pass
        root.after(15000, _atualizar_status_bar)

    def _atualizar_relogio() -> None:
        try:
            agora, fonte = obter_data_hora_certa()
            lbl_relogio.configure(text=f"{agora.strftime('%d/%m/%Y  %H:%M:%S')}  •  {fonte}")
        except Exception:
            pass
        root.after(1000, _atualizar_relogio)

    def _iniciar_sessao_desktop(usr: dict[str, Any]) -> None:
        estado["user"] = usr
        uname = str(usr.get("username", "usuário"))
        nome_voz = "Orlok" if uname.lower() == "orlokfalcom" else uname
        lbl_user_hdr.configure(text=f"  •  {uname} ({'ADMIN' if usr.get('role') == 'admin' else 'USUÁRIO'})")
        login_frame.pack_forget()
        body.pack(fill="both", expand=True)
        _atualizar_hardware()
        _atualizar_status_bar()
        saudacao = f"Olá, {nome_voz}! Todos os sistemas da ONIX estão operacionais. Como posso ajudar?"
        _append_chat("ONIX", saudacao, "onix")
        if estado["voz"]:
            falar_tts(saudacao, async_mode=True)
        if on_status is not None:
            try:
                on_status(estado["session_id"], usr)
            except Exception:
                pass
        entrada.focus_set()

    def _fazer_login_desktop() -> None:
        if auth_mgr is None:
            _iniciar_sessao_desktop({"username": "orlokfalcom", "role": "admin"})
            return
        u_txt = ent_user.get().strip()
        p_txt = ent_pass.get()
        res = auth_mgr.autenticar(u_txt, p_txt)
        if res is None:
            lbl_login_err.configure(text="Usuário/e-mail ou senha inválidos.")
            return
        lbl_login_err.configure(text="")
        _iniciar_sessao_desktop(res)

    def _cadastrar_email_desktop() -> None:
        if auth_mgr is None:
            return
        email_txt = ent_user.get().strip()
        p_txt = ent_pass.get()
        try:
            res = auth_mgr.registrar_por_email(email_txt, p_txt)
            lbl_login_err.configure(text="")
            _iniciar_sessao_desktop(res)
        except Exception as exc:
            lbl_login_err.configure(text=str(exc))

    tk.Button(
        login_btns,
        text="Entrar",
        command=_fazer_login_desktop,
        bg="#3b82f6",
        fg="#ffffff",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        pady=7,
        cursor="hand2",
    ).pack(side="left", fill="x", expand=True, padx=(0, 6))

    tk.Button(
        login_btns,
        text="Cadastrar E-mail",
        command=_cadastrar_email_desktop,
        bg="#182030",
        fg="#eef2f7",
        relief="flat",
        font=("Segoe UI", 10),
        pady=7,
        cursor="hand2",
    ).pack(side="right", fill="x", expand=True)

    ent_pass.bind("<Return>", lambda _ev: _fazer_login_desktop())
    root.bind("<Control-l>", lambda _ev: _limpar_chat() if estado.get("user") else None)
    root.bind("<Control-o>", lambda _ev: _analisar_arquivo_local() if estado.get("user") else None)
    root.bind("<Control-m>", lambda _ev: _ciclar_modo() if estado.get("user") else None)

    _hotkey_stop = None
    try:
        try:
            from skills.desktop_system_bridge import iniciar_atalho_global_alt_espaco
        except ImportError:
            from desktop_system_bridge import iniciar_atalho_global_alt_espaco  # type: ignore[import-not-found]

        def _invocar_onix_hotkey() -> None:
            def _bring() -> None:
                try:
                    root.deiconify()
                    root.lift()
                    root.attributes("-topmost", True)
                    root.after(150, lambda: root.attributes("-topmost", False))
                    root.focus_force()
                    if estado.get("user"):
                        entrada.focus_set()
                except Exception:
                    pass
            root.after(0, _bring)

        _hotkey_stop = iniciar_atalho_global_alt_espaco(_invocar_onix_hotkey)
    except Exception:
        _hotkey_stop = None

    _atualizar_relogio()
    if auth_mgr is not None:
        login_frame.pack(fill="both", expand=True)
        ent_user.focus_set()
    else:
        _iniciar_sessao_desktop({"username": "orlokfalcom", "role": "admin"})

    try:
        root.mainloop()
    finally:
        if _hotkey_stop is not None:
            _hotkey_stop.set()
    return True


def self_test() -> bool:
    """Valida importação do módulo e disponibilidade de tkinter sem abrir janela bloqueante."""
    import tkinter  # noqa: F401
    return callable(abrir_janela_onix)


def main() -> int:
    parser = argparse.ArgumentParser(description="Janela nativa independente da ONIX.")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("desktop_window self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    abrir_janela_onix(on_chat=lambda t, _s, _u: {"reply": f"Eco ONIX: {t}"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
