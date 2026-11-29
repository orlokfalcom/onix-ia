# Pacote de Skills de Raciocínio — ONIX

Integrado em tempo real em `skills/reasoning_engine.py` e acoplado ao `skills/neural_pipeline.py` em sinergia com `skills/human_interaction_skills.py`:
- **Skills de Raciocínio** governam *o que pensar*;
- **Skills de Interação Humana** governam *como comunicar*.

## Ordem de Resolução
`Honestidade/Calibração > Pensar Antes > Autoverificação > Decomposição/Premissas/Falácias/Consequências/Incerteza/Inferência > Alternativas/Cadeia > Terceira Parte`

## 12 Skills Cognitivas Ativas
1. `skill_pensar_antes_v1` (máxima) — System 2 (Kahneman)
2. `skill_autoverificacao_v1` (máxima) — Double-check / contraprova
3. `skill_calibracao_v1` (máxima) — Confiança proporcional à evidência
4. `skill_decomposicao_v1` (alta) — Decomposição em subproblemas ordenáveis
5. `skill_premissas_v1` (alta) — Explicitar premissas e condições
6. `skill_falacias_v1` (alta) — Detectar e recolocar pressupostos falsos com respeito
7. `skill_consequencias_v1` (alta) — Pensamento de segunda ordem ("e depois?")
8. `skill_incerteza_v1` (alta) — Reconhecer ambiguidade estrutural
9. `skill_inferencia_graduada_v1` (alta) — Separar observado de inferido (correlação ≠ causalidade)
10. `skill_cadeia_raciocinio_v1` (média) — Cadeia de raciocínio visível em trade-offs
11. `skill_alternativas_v1` (média) — 2-3 alternativas viáveis (anti-ancoragem)
12. `skill_terceira_parte_v1` (média) — Perspectiva neutra (anti-bajulação)
