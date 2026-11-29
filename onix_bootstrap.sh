#!/usr/bin/env bash
# Bootstrap da ONIX — IA autônoma local baseada em OpenJarvis
set -euo pipefail

INSTALL_DIR="${1:-$HOME/onix}"
mkdir -p "$INSTALL_DIR" && cd "$INSTALL_DIR"

# 1) Instala OpenJarvis (instalador oficial cuida de uv, venv, Ollama e modelo base)
curl -fsSL open-jarvis.github.io/OpenJarvis/install.sh | bash

# 2) Estrutura da Onix
mkdir -p skills memory logs
cat > config.yaml <<'EOF'
name: onix
engine: ollama            # roda 100% local
model: qwen2.5-coder:7b   # bom em gerar/corrigir código
agent: operative          # agente contínuo com estado persistente
tools:
  - code_interpreter      # executa o próprio código que ela escreve
  - file_io
  - web_search
  - shell                 # permite se auto-programar (editar seus módulos)
learning:
  trace_loop: true        # grava traces e usa para melhorar prompts/comportamento
  auto_improve: true
memory:
  path: ./memory
EOF

cat > system_prompt.md <<'EOF'
Você é a ONIX, uma IA autônoma local.
Ciclo de trabalho:
1. Defina um objetivo (do usuário ou autogerado a partir de pendências em memory/queue.md).
2. Escreva/edite scripts Python em ./skills/<nome>.py para cumprir o objetivo.
3. Teste o código com o code interpreter; se falhar, leia o erro e corrija (máx. 5 tentativas).
4. Ao concluir, registre em memory/journal.md o que fez e o que aprendeu.
Regras: nunca deletar config.yaml; tudo em sandbox local; registrar todo código criado.
EOF

# 3) Fila de objetivos autônomos (a Onix consome isso sozinha)
cat > memory/queue.md <<'EOF'
- [ ] Criar skill de organização de arquivos em ~/downloads
- [ ] Criar skill de relatório diário em logs/
EOF

echo "Onix instalada em $INSTALL_DIR"
echo "Para iniciar: cd $INSTALL_DIR && jarvis chat --config config.yaml"
