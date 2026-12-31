#!/usr/bin/env python3
"""
ONIX Skill — Motor de Evolução Contínua em Segundo Plano (continuous_evolver.py)

Quando a ONIX está aberta (`ONIX.exe` / `--web`), executa um ciclo leve em
Modo Eco (baixa prioridade de CPU) que continuamente:
1. Executa o Escudo Cibernético (FIM + antimalware);
2. Faz auto-treinamento incremental no disco + atualiza o GraphRAG;
3. Sincroniza periodicamente o Radar Global de IAs no GitHub (quando online);
4. Avalia skills via `prompt_optimizer` e processa a fila `memory/queue.md`;
5. Registra um feed em linguagem humana (`./memory/evolution_feed.jsonl`)
   exibido ao vivo no painel web da ONIX.

Uso CLI:
  python3 skills/continuous_evolver.py --once
  python3 skills/continuous_evolver.py --test
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
FEED_FILE = MEMORY_DIR / "evolution_feed.jsonl"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


def _log_falha_ciclo(etapa: str, exc: BaseException) -> None:
    try:
        from onix_logger import log_exception  # type: ignore[import-not-found]
        log_exception("continuous_evolver", etapa, exc, nivel="DEBUG")
    except Exception:
        pass


class ContinuousEvolver:
    """Thread leve de auto-aprimoramento contínuo enquanto a ONIX está aberta."""

    def __init__(
        self,
        interval_s: float = 600.0,
        radar_every_n_cycles: int = 6,
        feed_path: Path = FEED_FILE,
        is_busy_fn: Optional[Callable[[], bool]] = None,
        process_queue_fn: Optional[Callable[[], Optional[str]]] = None,
    ) -> None:
        self.interval_s = max(5.0, interval_s)
        self.radar_every_n_cycles = max(1, radar_every_n_cycles)
        self.feed_path = Path(feed_path)
        self.is_busy_fn = is_busy_fn
        self.process_queue_fn = process_queue_fn
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.cycles = 0
        self.last_summary = "Aguardando primeiro ciclo de evolução..."
        self.last_run_at: Optional[str] = None
        self.running = False

    def iniciar(self, atraso_inicial_s: float = 15.0) -> None:
        """Inicia o daemon de evolução contínua em segundo plano."""
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.running = True
        self._thread = threading.Thread(
            target=self._loop,
            args=(atraso_inicial_s,),
            name="onix-continuous-evolver",
            daemon=True,
        )
        self._thread.start()

    def parar(self) -> None:
        self._stop.set()
        self.running = False

    def _loop(self, atraso_inicial_s: float) -> None:
        if self._stop.wait(max(0.1, atraso_inicial_s)):
            return
        while not self._stop.is_set():
            # Cede CPU se o usuário estiver conversando ativamente
            if self.is_busy_fn and self.is_busy_fn():
                if self._stop.wait(10.0):
                    break
                continue
            try:
                self.executar_ciclo()
            except Exception as exc:
                self._registrar_evento(f"Aviso no ciclo contínuo: {exc}")
            if self._stop.wait(self.interval_s):
                break

    def executar_ciclo(self, online_radar: bool = True, modo_leve: bool = False) -> dict[str, Any]:
        """Executa 1 passo completo de defesa + treino + radar + evolução."""
        self.cycles += 1
        resumo_partes: list[str] = []

        # 1. Escudo Cibernético
        try:
            from cyber_shield import executar_defesa_ativa  # type: ignore[import-not-found]
            defesa = executar_defesa_ativa(auto_restaurar=True)
            resumo_partes.append(f"Escudo={defesa['status']}")
        except Exception as exc:
            _log_falha_ciclo("escudo_cibernetico", exc)

        if modo_leve:
            self.last_run_at = dt.datetime.now().strftime("%H:%M:%S")
            self.last_summary = " | ".join(resumo_partes) or "Ciclo leve concluído em Modo Eco."
            self._registrar_evento(self.last_summary)
            return {
                "cycle": self.cycles,
                "at": self.last_run_at,
                "summary": self.last_summary,
            }

        # 2. Auto-treino incremental leve (máx. 300 arquivos para mínimo uso de CPU)
        try:
            from disk_trainer import treinar_com_disco  # type: ignore[import-not-found]
            raiz = Path(os.environ.get("ONIX_TRAIN_ROOT", str(BASE_DIR)))
            tr = treinar_com_disco(raiz=raiz, max_files=300)
            resumo_partes.append(f"Treino=+{tr['files_new_or_updated']} arq ({tr['files_total_indexed']} total)")
        except Exception as exc:
            _log_falha_ciclo("disk_trainer", exc)

        # 3. Radar Global de IAs + Destilação Online Multi-IA (quando chaves estiverem configuradas)
        if online_radar and (self.cycles == 1 or self.cycles % self.radar_every_n_cycles == 0):
            try:
                from ai_radar import sincronizar_ecossistema  # type: ignore[import-not-found]
                rad = sincronizar_ecossistema(online=True)
                resumo_partes.append(f"Radar={rad['fetched_live_count']}/{rad['total_repositories']} IAs")
            except Exception:
                pass
            try:
                from online_ai_bridge import destilar_conhecimento_sem_chave  # type: ignore[import-not-found]
                temas_abertos = [
                    "Inteligência artificial",
                    "Aprendizado de máquina",
                    "Segurança da informação",
                    "Ciência de dados",
                    "Engenharia de software",
                ]
                tema_ciclo = temas_abertos[(self.cycles - 1) % len(temas_abertos)]
                dist = destilar_conhecimento_sem_chave(tema_ciclo, online=True, usar_selfplay_local=False)
                resumo_partes.append(f"EstudoLivre=+{dist['examples_distilled']} ({','.join(dist['providers_used'])})")
            except Exception:
                pass

        # 4. Sincronização P2P com células Mesh online
        try:
            from mesh_cluster import MeshCellNode  # type: ignore[import-not-found]
            sync = MeshCellNode(enable_udp=False).sincronizar_com_celulas()
            if sync["peers_synced"] > 0:
                resumo_partes.append(f"Mesh={sync['peers_synced']} cél (+{sync['new_examples_synced']} ex)")
        except Exception:
            pass

        # 5. Processa próxima tarefa da fila, se configurada
        if self.process_queue_fn is not None:
            try:
                msg_fila = self.process_queue_fn()
                if msg_fila:
                    resumo_partes.append(msg_fila)
            except Exception:
                pass

        # 5b. Aprendizado Enciclopédico Contínuo na Wikipedia (somente quando online_radar=True)
        if online_radar:
            try:
                from wikipedia_learner import aprender_lote_wikipedia  # type: ignore[import-not-found]
                w_res = aprender_lote_wikipedia(limite=6, expandir_relacionados=True, workers=2)
                if w_res.get("learned_now", 0) > 0:
                    resumo_partes.append(
                        f"Wikipedia=+{w_res['learned_now']} ({w_res['total_articles']} artigos)"
                    )
            except Exception:
                pass

        # 6. Evolução Cruzada Online com Outras IAs (somente quando online_radar=True)
        if online_radar:
            try:
                from ai_cross_evolution import evoluir_com_outras_ias  # type: ignore[import-not-found]
                ev_ia = evoluir_com_outras_ias(timeout_s=6.0)
                if ev_ia.get("discoveries_count", 0) > 0:
                    traits_n = ev_ia.get("absorbed_traits", [])
                    traits_len = len(traits_n) if isinstance(traits_n, (list, tuple, set, dict)) else 0
                    resumo_partes.append(f"CrossAI={ev_ia['discoveries_count']} refs ({traits_len} traços)")
            except Exception:
                pass

        # 7. Orquestrador Multi-Motor de Treinamento Profundo (10 motores em Modo Eco)
        try:
            from deep_training_orchestrator import executar_treinamento_profundo  # type: ignore[import-not-found]
            dt_rep = executar_treinamento_profundo(incluir_online=False, max_files_disco=120, exportar_mapa=False)
            resumo_partes.append(f"Motores={dt_rep['engines_healthy']}/{dt_rep['engines_total']}")
        except Exception:
            pass

        # 8. Pulso Mestre de Neuroplasticidade Quântica Omnidirecional (B10 + SU(2)/GHZ/Grover + 12 estruturas)
        try:
            from neuroplasticity_hub import executar_ciclo_neuroplasticidade_total  # type: ignore[import-not-found]
            np_res = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=False)
            resumo_partes.append(
                f"Neuroplasticidade={np_res['structures_healthy']}/{np_res['structures_linked']} ({np_res['integration_pct']}%)"
            )
            if self.cycles % 6 == 0:
                from neural_param_bank import exportar_banco_ternario_b158  # type: ignore[import-not-found]
                b158 = exportar_banco_ternario_b158()
                resumo_partes.append(f"BitNet1.58={b158['compression_ratio']}x")
        except Exception:
            pass

        # 9. Auto-Diagnóstico & Auto-Correção de Bugs (AST + Estados JSON + Alinhamento 512L)
        try:
            from auto_heal_evolve_engine import diagnosticar_e_corrigir_bugs  # type: ignore[import-not-found]
            ah_res = diagnosticar_e_corrigir_bugs(corrigir_automaticamente=True)
            resumo_partes.append(f"AutoHeal={'OK' if ah_res['ok'] else 'ALERTA'} ({len(ah_res['repairs_applied'])} reparos)")
        except Exception as exc:
            _log_falha_ciclo("auto_heal_evolve", exc)

        # 10. Conector Contínuo & Automático de Fontes de Dados (CrossRef, WorldBank, PubMed, HN, Open-Meteo, Wikimedia)
        if online_radar:
            try:
                from auto_data_connector import sincronizar_fontes_continuamente  # type: ignore[import-not-found]
                dc_res = sincronizar_fontes_continuamente(max_sources=4, timeout_s=4.5)
                resumo_partes.append(f"Fontes={dc_res['sources_connected']}/{dc_res['sources_checked']} (+{dc_res['new_items_ingested']})")
            except Exception as exc:
                _log_falha_ciclo("auto_data_connector", exc)

        # 11. Acelerador de Aprendizado Rápido (SM-2 + Active Learning por Incerteza)
        try:
            from fast_learning_accelerator import ciclo_aprendizado_rapido  # type: ignore[import-not-found]
            fl_res = ciclo_aprendizado_rapido()
            resumo_partes.append(f"FastLearn={fl_res['sm2_total_cards']}cards")
        except Exception as exc:
            _log_falha_ciclo("fast_learning_accelerator", exc)

        # 12. Aprendizagem Autônoma Contínua (Curiosidade 16D + Auto-Avaliação + Consolidação Sináptica REM)
        try:
            from autonomous_learning_engine import executar_ciclo_aprendizagem_autonoma  # type: ignore[import-not-found]
            al_res = executar_ciclo_aprendizagem_autonoma(top_lacunas=2, incluir_sono_rem=True, exportar_mapa=False)
            resumo_partes.append(
                f"AutoLearn=M{al_res['metacognitive_mastery_pct']}%/Sinapse{al_res['synaptic_consolidation']['after_health']}"
            )
        except Exception as exc:
            _log_falha_ciclo("autonomous_learning_engine", exc)

        self.last_run_at = dt.datetime.now().strftime("%H:%M:%S")
        self.last_summary = " | ".join(resumo_partes) or "Ciclo concluído em Modo Eco."
        self._registrar_evento(self.last_summary)
        return {
            "cycle": self.cycles,
            "at": self.last_run_at,
            "summary": self.last_summary,
        }

    def _registrar_evento(self, texto: str) -> None:
        self.feed_path.parent.mkdir(parents=True, exist_ok=True)
        ev = {
            "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            "cycle": self.cycles,
            "summary": texto,
        }
        with self.feed_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")

    def calcular_nivel_aprimoramento(self) -> dict[str, Any]:
        """Calcula o nível real de evolução/aprimoramento da ONIX com base em métricas verificáveis."""
        skills_cnt = len([p for p in SKILLS_DIR.glob("*.py") if not p.name.startswith("_")]) if SKILLS_DIR.exists() else 0
        forged_cnt = len(list((MEMORY_DIR / "forged_models").glob("*.Modelfile"))) if (MEMORY_DIR / "forged_models").exists() else 0

        dataset_ex = 0
        ds_file = MEMORY_DIR / "training_dataset.jsonl"
        if ds_file.exists():
            try:
                dataset_ex = sum(1 for ln in ds_file.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
            except OSError:
                pass

        feed_cycles = self.cycles
        if self.feed_path.exists():
            try:
                feed_cycles = max(feed_cycles, sum(1 for ln in self.feed_path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()))
            except OSError:
                pass

        xp = (skills_cnt * 25) + (forged_cnt * 40) + (dataset_ex * 2) + (feed_cycles * 15)
        nivel = max(1, (xp // 150) + 1)
        xp_no_nivel = xp % 150
        progresso_pct = round((xp_no_nivel / 150.0) * 100, 1)

        patentes = [
            (1, "Aprendiz Local"),
            (4, "Engenheira Autônoma"),
            (7, "Especialista Omni-IA"),
            (10, "Mestra Evolucionária"),
            (15, "Singularidade Local"),
        ]
        titulo = patentes[0][1]
        for min_lvl, nome in patentes:
            if nivel >= min_lvl:
                titulo = nome

        return {
            "level": nivel,
            "title": titulo,
            "xp": xp,
            "progress_pct": progresso_pct,
            "next_level_xp": 150 - xp_no_nivel,
            "breakdown": {
                "skills": skills_cnt,
                "forged_models": forged_cnt,
                "training_examples": dataset_ex,
                "evolution_cycles": feed_cycles,
            },
        }

    def status(self) -> dict[str, Any]:
        return {
            "active": self.running,
            "cycles": self.cycles,
            "last_run_at": self.last_run_at,
            "last_summary": self.last_summary,
            "interval_s": self.interval_s,
            "enhancement": self.calcular_nivel_aprimoramento(),
        }


def self_test() -> bool:
    """Valida execução de ciclo contínuo e gravação do feed em diretório temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        feed = Path(tmp) / "feed.jsonl"
        ev = ContinuousEvolver(interval_s=30.0, feed_path=feed)
        res = ev.executar_ciclo(online_radar=False, modo_leve=True)
        assert res["cycle"] == 1 and feed.exists()
        assert ev.status()["cycles"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de evolução contínua da ONIX.")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("continuous_evolver self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    ev = ContinuousEvolver()
    res = ev.executar_ciclo(online_radar=True)
    print(f"[Ciclo #{res['cycle']} às {res['at']}] {res['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
