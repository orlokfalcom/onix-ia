# ONIX Sovereign Guard — Playbook de Validação de Mercado & Piloto Pago (PoC 30 Dias)

> Documento comercial estruturado para atender à **Condição 4 (Validação de Mercado)** e converter empresas-alvo em pilotos pagos e contratos anuais recorrentes (ARR).
>
> **Nota de Transparência ao Investidor:** O produto técnico (`ONIX Sovereign Guard`), o instalador/container on-premise e os benchmarks reproduzíveis estão **100% construídos e operacionais**. A assinatura de cartas de intenção (LOIs) e contratos de piloto pago abaixo representa a **fase ativa de execução comercial** com os primeiros 3 a 5 clientes-âncora.

---

## 1. Produto Comercial Ancora: ONIX Sovereign Guard
**Dor real resolvida:** Departamentos Jurídicos, Fintechs, Clínicas/Hospitais e Indústrias querem acelerar a revisão de contratos, prontuários e políticas com IA, mas enfrentam **3 bloqueios reais**:
1. **Proibição LGPD / Sigilo:** não podem enviar CPF, CNPJ, contratos sigilosos ou dados clínicos para nuvens públicas (OpenAI/Anthropic/Google).
2. **Prompt Injection em Documentos Externos:** anexos de terceiros podem sequestrar agentes de IA corporativos.
3. **Custo Imprevisível por Token:** gastos crescentes em dólar com APIs + ferramentas separadas de DLP.

**Solução ONIX Sovereign Guard (`GET /product/guard` + `POST /api/product/audit-document`):**
- Implantação **100% On-Premise / Air-Gapped** em < 15 minutos (`Docker` ou executável Python stdlib sem `pip`).
- **Quarentena CaMeL** contra Prompt Injection indireto em documentos externos.
- **Anonimização LGPD/DLP automática** (CPF, CNPJ, e-mail, telefone, cartão, tokens) antes de qualquer compartilhamento.
- **Detecção de Cláusulas de Risco** + **Memória Temporal de Versões Contratuais** + **Trilha Imutável SHA-256 em SQLite**.

---

## 2. Perfil de Cliente Ideal (ICP — Primeiros 5 Pilotos Pagos)

| Vertical | Decisor-Alvo | Dor Imediata | Ticket Piloto (30d) | ARR Alvo (Anual) |
|---|---|---|---|---|
| **Escritórios Jurídicos & Legal Ops** | Sócio / Head Jurídico | Revisão de 200+ contratos/mês com sigilo absoluto | R\$ 4.500 | R\$ 36.000 – R\$ 72.000 |
| **Fintechs, Bancos & Compliance** | CISO / DPO / Compliance | Auditoria LGPD/BACEN sem saída de dados para nuvem | R\$ 7.500 | R\$ 72.000 – R\$ 144.000 |
| **Saúde & Clínicas (LGPD Sensível)** | Diretor de TI / DPO | Anonimização e triagem de prontuários/laudos | R\$ 5.000 | R\$ 48.000 – R\$ 96.000 |
| **Indústria / Engenharia (IP Sigiloso)** | CTO / P&D | Análise técnica de specs e fornecedores air-gapped | R\$ 6.000 | R\$ 60.000 – R\$ 120.000 |

---

## 3. Estrutura do Piloto Pago de 30 Dias (PoC com Critérios Objetivos de Aceite)

- **Semana 1 (Deploy & Integração):** instalação on-premise (Docker non-root), calibração de regras contratuais/LGPD do cliente e integração com pasta/API interna.
- **Semana 2–3 (Operação Assistida):** auditoria de 100 a 500 documentos reais do cliente em ambiente isolado (0 bytes para internet).
- **Semana 4 (Auditoria de ROI & Conversão):** entrega do relatório executivo assinado (SHA-256) comparando tempo/custo antes vs. depois.

### Critérios Objetivos de Sucesso (KPIs de Conversão para Contrato Anual)
1. **Privacidade:** `0 bytes` de dados enviados para fora da rede do cliente (auditável por firewall).
2. **Segurança:** `100%` de bloqueio em teste simulado de Prompt Injection oculto em PDFs/contratos.
3. **LGPD/DLP:** `>= 98%` de detecção/mascaramento automático de CPF/CNPJ/e-mails/segredos.
4. **Eficiência:** redução `>= 50%` no tempo de primeira triagem jurídica/compliance.
5. **Economia TCO:** custo previsível fixo até **93,6% menor** que APIs cloud + proxy DLP externo em alto volume.

---

## 4. Tabela de Precificação Comercial (Licença On-Premise / SaaS Soberano)

| Plano | Implantação | Limite | Preço Mensal | Diferenciais |
|---|---|---|---|---|
| **Starter Sovereign** | 1 servidor local / Docker | Até 10 usuários / 2.000 docs/mês | **R\$ 2.900/mês** | Guard LGPD + CaMeL + Trilha SQLite SHA-256 |
| **Business Compliance** | On-Premise / VPC privada | Até 50 usuários / 15.000 docs/mês | **R\$ 6.900/mês** | + Memória Temporal Multi-Versão + Regras Customizadas + API/A2A |
| **Enterprise Air-Gapped** | Cluster isolado / Sem internet | Ilimitado + SLA dedicado | **R\$ 14.900+/mês** | + Fine-Tuning LoRA/SecAlign dedicado + Suporte DPO/CISO |

---

## 5. Modelo de Carta de Intenção (LOI) — Pronta para Assinatura de Empresas-Piloto

```text
CARTA DE INTENÇÃO — PILOTO COMERCIAL (PoC 30 DIAS) — ONIX SOVEREIGN GUARD

Empresa Participante: [RAZÃO SOCIAL], CNPJ [00.000.000/0001-00]
Fornecedora: ONIX IA (Solução ONIX Sovereign Guard v5.0)

1. OBJETO: Avaliação em ambiente controlado (on-premise / 0 bytes egress externo) do
   ONIX Sovereign Guard para auditoria automatizada LGPD, revisão de riscos contratuais
   e proteção CaMeL contra injeção de comandos em documentos corporativos.
2. PRAZO E VALOR DO PILOTO: 30 (trinta) dias corridos pelo valor promocional de
   R$ [4.500,00], integralmente abatível na assinatura do plano anual.
3. PROPRIEDADE DOS DADOS: 100% dos documentos e bancos gerados permanecem sob posse
   exclusiva da Empresa Participante, sem qualquer transferência para nuvem externa.
4. CONVERSÃO CONDICIONADA A RESULTADO: Atingidos os KPIs de aceite (0 vazamentos externos,
   100% bloqueio de injeção no teste controlado e redução >= 50% no tempo de triagem),
   a Empresa manifesta intenção de contratar o Plano [Starter / Business] por 12 meses.

Local e Data: ___________________________
Assinatura Empresa Participante: ___________________________
Assinatura ONIX IA: ___________________________
```
