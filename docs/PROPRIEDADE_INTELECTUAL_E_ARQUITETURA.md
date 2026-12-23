# ONIX v6.0 — Propriedade Intelectual, Arquitetura e Governança de Dados

> Documento de Due Diligence Técnica e Jurídica (Condição 5 — Propriedade Intelectual).
> Auditoria reproduzível via: `py -3 onix/skills/ip_license_auditor.py --audit`

---

## 1. Titularidade e Inventário Auditável do Código-Fonte

| Indicador de Propriedade Intelectual | Valor Auditado | Evidência Reproduzível |
|---|---|---|
| **Arquivos-fonte Python autorais (`onix/`, `tests/`)** | **117+ módulos** | `ip_license_auditor.py --audit` |
| **Volume de código autoral original** | **~44.300+ LOC** | Contagem determinística via AST |
| **Dependências externas obrigatórias (`pip`)** | **0 (zero)** | 100% Python Standard Library (PSF) |
| **Violações GPL / AGPL / Copyleft obrigatórias** | **0 (zero)** | Verificação automática em CI (`test_onix_integration.py`) |
| **Integridade do código em produção (FIM)** | **SHA-256 selado** | `sync_vault.py` + `cyber_shield.py` |
| **Vulnerabilidades estáticas AST** | **0 achados** | `autonomous_cyber_defense.auditar_codigo_profundo()` |

### Passos Recomendados para Formalização Jurídica (Pre-Seed / Seed)
1. **Registro de Programa de Computador no INPI (Brasil):** utilizar o hash consolidado `source_tree_sha256` gerado por `ip_license_auditor.py` (o INPI aceita o resumo digital SHA-256 do código-fonte com emissão rápida de certificado de titularidade).
2. **Cessão de IP para a Pessoa Jurídica (CNPJ/HoldCo):** formalizar Contrato de Cessão de Direitos Patrimoniais de Software dos fundadores para a sociedade investida no momento da constituição/rodada.
3. **Marca Nominativa ONIX:** protocolar pedido de registro de marca nas classes NCL 09 (software) e NCL 42 (SaaS/IA) no INPI.

---

## 2. Arquitetura Técnica Consolidada

```mermaid
flowchart TD
    User["Usuário / Cliente Corporativo"] --> WebUI["Web UI + REST API + A2A (web_ui.py)"]
    WebUI --> Guard["ONIX Sovereign Guard (LGPD + Contratos + CaMeL)"]
    WebUI --> Cyber["Defesa Autônoma Multicamada (12 Famílias + DLP)"]
    Guard --> Camel["Quarentena CaMeL (Separação Dados vs Controle)"]
    Camel --> Core["Núcleo Neural 512x16D + MLP Backprop Real"]
    Core --> Plastic["Neuroplasticidade Situacional (Surprise-Gated + EWC)"]
    Core --> Reason["Raciocínio Verificável (SAT + Matemática + BNCC)"]
    Core --> Mem["Memória Temporal Atômica (Graphiti/Mem0) + SQLite"]
    Core --> Router["Roteador Local-First (Qwen3 / Gemma 3-4 / Phi-4 / Speculative)"]
    Mem --> AuditDB["Trilha Imutável SQLite + Checkpoints SHA-256"]
```

### Separação Rigorosa de Camadas & Transparência Métrica
- **Pesos efetivamente materializados:** `532.211` parâmetros float32 no núcleo Python (`neural_16d_params.bin` + estado) e `2.880` pesos `Float32Array` no classificador neural interativo (`64→32→16→16`, Adam + EWC + Holdout).
- **Acoplamentos calculados matematicamente (implícitos):** `262.144` (`512×512`) via projeções fatoradas por blocos.
- **Arestas representadas visualmente:** `3.910` arestas esparsas em GPU WebGL / Canvas 2D.
- **Capacidade teórica (não materializada):** `25.165.824` (`512×512×96`), explicitamente documentada como envelope teórico.

---

## 3. Modelo de Ameaças e Conformidade de Segurança
- **Bloqueio Red-Team verificado:** `16/16` vetores críticos bloqueados (`100%`), `0` falsos positivos em prompts benignos.
- **Defesa contra Prompt Injection Indireto (OWASP LLM Top 10):** arquitetura **CaMeL** (isolamento de documentos em quarentena + controle estrito de `PRIVILEGED_CAPABILITIES`).
- **Segurança de Servidor:** CSP restritiva, cookies `HttpOnly`/`SameSite=Strict`, RBAC sem credenciais hardcoded (CWE-798 corrigida), container Docker hardened `non-root` e `read_only`.

---

## 4. Direitos sobre Dados e Licenciamento
- **Licença do Núcleo:** Proprietária / Avaliação Comercial ([LICENSE](../LICENSE)).
- **Atribuições e Opcionais:** Todas as bibliotecas opcionais possuem licenças permissivas (BSD-3, MIT, Apache-2.0), listadas em [NOTICE.md](../NOTICE.md).
- **Propriedade dos Dados do Cliente:** 100% do cliente. Execução on-premise/air-gapped garante **0 bytes de egress externo**, aderência nativa à LGPD e ausência de uso de dados de clientes para retreino de modelos de terceiros.
