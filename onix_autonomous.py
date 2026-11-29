#!/usr/bin/env python3
"""ONIX — loop autônomo: pega objetivos da fila, escreve código, testa, corrige."""
import subprocess, pathlib, time, datetime

ROOT = pathlib.Path(__file__).parent
QUEUE, JOURNAL = ROOT / "memory/queue.md", ROOT / "memory/journal.md"

def run_jarvis(task: str) -> str:
    # Usa o agente ReAct do OpenJarvis com prompt de tarefa única
    result = subprocess.run(
        ["jarvis", "run", "--config", str(ROOT/"config.yaml"),
         "--prompt", f"{task}\nSiga o protocolo do system_prompt.md. "
                     "Escreva, teste e corrija o código antes de finalizar."],
        capture_output=True, text=True, timeout=3600)
    return result.stdout + result.stderr

def log(msg):
    with open(JOURNAL, "a") as f:
        f.write(f"\n## {datetime.datetime.now():%Y-%m-%d %H:%M} — {msg}\n")

def main():
    while True:
        tasks = [l[6:].strip() for l in QUEUE.read_text().splitlines()
                 if l.startswith("- [ ]")]
        if not tasks:
            print("Fila vazia. Aguardando 10 min..."); time.sleep(600); continue
        task = tasks[0]
        print(f"[ONIX] Executando: {task}")
        out = run_jarvis(task)
        log(f"Tarefa: {task}\nResultado: {out[-2000:]}")
        QUEUE.write_text(QUEUE.read_text().replace(f"- [ ] {task}", f"- [x] {task}", 1))

if __name__ == "__main__":
    main()
