# NOTICE — Atribuições, Licenças Opcionais e Governança de Dados (ONIX v5.0)

## 1. Núcleo Proprietário (Zero Dependências Externas Obrigatórias)
O núcleo operacional da ONIX (`onix/` e `tests/`) foi auditado via AST (`onix/skills/ip_license_auditor.py`) e executa **100% sobre a Python Standard Library** (Python Software Foundation License — permissiva, compatível com uso comercial proprietário), com:
- **0 dependências externas obrigatórias (`pip`)**;
- **0 dependências copyleft / GPL / AGPL obrigatórias**.

## 2. Integrações Opcionais de Terceiros (Isoladas via `try/except ImportError`)
Caso o cliente opte por habilitar aceleração adicional, os componentes abaixo são **estritamente opcionais** e sujeitos às suas respectivas licenças permissivas:

| Componente Opcional | Licença | Tipo | Finalidade na ONIX |
|---|---|---|---|
| `numpy` | BSD-3-Clause | Permissiva | Aceleração vetorial opcional do núcleo neural |
| `faster_whisper` / `whisper.cpp` | MIT | Permissiva | Transcrição STT local opcional |
| `kokoro` / `piper` | Apache-2.0 / MIT | Permissiva | Síntese vocal neural local opcional |
| `Ollama` / `llama.cpp` | MIT | Permissiva | Runtime opcional para modelos locais (Qwen3, Gemma 3/4, Phi-4) |
| `PyTorch` / `transformers` / `peft` | BSD-3 / Apache-2.0 | Permissiva | Script opcional de fine-tuning LoRA/DPO em GPU (`onix/memory/train_onix_lora.py`) |

## 3. Segregação Legal e Direitos sobre Dados
1. **Código-fonte e Datasets Sintéticos ONIX:** 100% autorais/proprietários (`onix_secalign_dpo_dataset.jsonl`, `onix_grpo_verifiable_dataset.jsonl`).
2. **Base Enciclopédica Aberta Opcional (`wiki_knowledge.db`):** Conteúdo da Wikipédia utilizado exclusivamente sob licença **Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0)**, mantido em banco SQLite segregado do código proprietário e desabilitável em implantações corporativas air-gapped.
3. **Dados Corporativos do Cliente:** 100% propriedade exclusiva do cliente. Todo processamento ocorre localmente (`0 bytes` enviados para APIs externas), em conformidade nativa com a **LGPD (Lei 13.709/2018)**.
