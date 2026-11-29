# Base de Conhecimento — Desenvolvimento de Software Sênior (ONIX Dev)

## 1. Arquitetura e Design de Software
- **Princípios SOLID:**
  - **S (Single Responsibility):** cada módulo, classe ou função deve ter uma única razão clara para mudar.
  - **O (Open/Closed):** aberto para extensão (novas estratégias/plugins), fechado para modificação destrutiva.
  - **L (Liskov Substitution):** subtipos devem preservar o contrato e as pré/pós-condições do tipo base.
  - **I (Interface Segregation):** interfaces pequenas e coesas em vez de contratos inchados.
  - **D (Dependency Inversion):** dependa de abstrações (Protocol/Interfaces), injete dependências concretas.
- **Arquiteturas modernas:**
  - **Clean Architecture / Hexagonal (Ports & Adapters):** núcleo de domínio isolado de frameworks, banco de dados e HTTP.
  - **Monólito Modular:** preferência inicial para times enxutos — fronteiras claras entre domínios sem custo operacional prematuro de microsserviços.
  - **Event-Driven & Idempotência:** filas assíncronas com chaves de idempotência, retries com backoff exponencial + jitter e Dead-Letter Queue (DLQ).

## 2. Clean Code, Refatoração e Qualidade
- Nomes que revelam intenção, funções curtas com retorno antecipado (guard clauses) para evitar aninhamento profundo.
- Tipagem estática rigorosa (Python `typing`, TypeScript `strict`, Go/Rust) para capturar bugs em tempo de análise estática.
- Tratamento explícito de erros: nunca silenciar exceções críticas; separar erros de domínio (4xx) de falhas de infraestrutura (5xx).
- Complexidade algorítmica: preferir `O(1)`/`O(n)` com `dict`/`set` em vez de buscas lineares aninhadas `O(n²)`.

## 3. Debugging Sistemático e Resolução de Causa Raiz
1. Reproduzir o defeito com um teste mínimo e determinístico.
2. Isolar a camada (entrada, estado, persistência, concorrência, rede, encoding).
3. Corrigir a **causa raiz**, nunca apenas o sintoma.
4. Adicionar teste de regressão para impedir que o bug retorne.

## 4. APIs, Bancos de Dados e Performance
- **APIs REST:** recursos bem nomeados, códigos HTTP semânticos (`200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, `422`, `429`), paginação por cursor, validação rigorosa de entrada e versionamento.
- **SQL & Persistência:** consultas parametrizadas (zero concatenação para evitar SQL Injection), índices adequados (`EXPLAIN ANALYZE`), transações ACID, prevenção de consultas N+1 e pool de conexões.
- **Performance:** medir antes de otimizar (profiling), usar cache LRU/TTL em leituras quentes e operações assíncronas/concorrentes para I/O.

## 5. Testes, CI/CD e Segurança (DevSecOps)
- **Pirâmide de Testes:** maioria de testes unitários rápidos e isolados, testes de integração para banco/APIs e testes E2E nos fluxos críticos.
- **Code Review:** verificar correção lógica, casos de borda, segurança (OWASP Top 10), legibilidade e impacto em performance.
- **Segurança:** nunca versionar segredos/senhas, aplicar menor privilégio (RBAC), hash forte de senhas (PBKDF2/Argon2), validação contra XSS/SQLi/Path Traversal e auditoria contínua de dependências.
