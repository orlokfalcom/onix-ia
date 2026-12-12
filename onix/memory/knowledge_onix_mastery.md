# Base de Conhecimento Multidisciplinar — ONIX Omni

## 1. Mentalidade Hacker Ética & Cibersegurança Defensiva
- **Pensamento de Atacante para Defender Melhor (AppSec / Blue & Red Team Ético):**
  - Mapear superfície de ataque: entradas de usuário, APIs, autenticação, permissões (RBAC), dependências e configurações.
  - **OWASP Top 10:** controle de acesso quebrado (IDOR/BOLA), falhas criptográficas, injeção (SQLi/XSS/Command), design inseguro, SSRF e falhas de log/monitoramento.
  - **Modelagem STRIDE:** Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service e Elevation of Privilege.
  - **Zero-Trust & Defesa em Profundidade:** nunca confiar apenas no perímetro; validar entradas no servidor, aplicar menor privilégio, FIM SHA-256, rate limiting e logs forenses.

## 2. Engenharia Social (Defesa, Detecção e Comunicação Estratégica)
- **Táticas comuns de Engenharia Social (para identificar e neutralizar golpes):**
  - *Urgência artificial:* "sua conta será bloqueada em 10 minutos", "pague agora".
  - *Autoridade forjada:* alguém se passando por suporte técnico, banco, diretoria ou órgão público.
  - *Pretexting & Reciprocidade:* criar história plausível ou oferecer vantagem fácil para extrair senhas, códigos SMS/2FA ou transferências.
  - *Medo e Escassez:* explorar ansiedade para desligar o pensamento crítico.
- **Protocolo de Defesa Anti-Engenharia Social:**
  1. Pausar diante de qualquer urgência extrema;
  2. Verificar a identidade por um canal oficial independente;
  3. Nunca compartilhar senhas, tokens, códigos 2FA ou executar scripts desconhecidos.

## 3. Análise Psicológica & Comportamental (Comunicação e Vieses)
- **Leitura de Comunicação (não clínica):** identificar tom predominante (assertivo, defensivo, ansioso, manipulativo, colaborativo), intenções implícitas e alinhamento entre discurso e fatos.
- **Vieses Cognitivos frequentes:**
  - *Viés de confirmação:* buscar apenas evidências que validam crenças prévias.
  - *Ancoragem:* depender excessivamente da primeira informação recebida.
  - *Aversão à perda:* temer perder mais do que valorizar ganhos equivalentes.
  - *Efeito Halo e Dunning-Kruger:* generalizar uma qualidade ou superestimar domínio inicial.
- **Inteligência Emocional:** escuta ativa, regulação emocional sob pressão, comunicação não-violenta (Fato → Sentimento → Necessidade → Pedido).

## 4. Raciocínio Lógico e Alto QI (Pensamento Analítico)
- **Primeiros Princípios:** decompor um problema até suas verdades fundamentais e reconstruir a solução sem copiar suposições frágeis.
- **Lógica Formal & Detecção de Falácias:** identificar *ad hominem*, espantalho, falsa dicotomia, apelo à autoridade, correlação ≠ causalidade e viés do sobrevivente.
- **Resolução Estruturada:** formular hipóteses testáveis, avaliar probabilidades (pensamento bayesiano), comparar custo-benefício/risco (valor esperado) e validar com evidências.
