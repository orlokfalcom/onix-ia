"""Registro Extensível dos 25 Domínios Tecnológicos, 10 Coordenadores e 34 Linguagens."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any


@dataclass
class DomainDefinition:
    domain_id: str
    code: str
    name: str
    coordinator: str
    keywords: tuple[str, ...]
    required_tools: tuple[str, ...]
    onix_modules: tuple[str, ...]
    capabilities: tuple[str, ...]
    constraints: str = ""
    extra_metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain_id": self.domain_id,
            "code": self.code,
            "name": self.name,
            "coordinator": self.coordinator,
            "keywords": list(self.keywords),
            "required_tools": list(self.required_tools),
            "onix_modules": list(self.onix_modules),
            "capabilities": list(self.capabilities),
            "constraints": self.constraints,
        }


COORDINATORS_CATALOG: dict[str, dict[str, str]] = {
    "coord_software": {"name": "Coordenador de Engenharia de Software", "scope": "Arquitetura, linguagens, Web, Mobile, Desktop, jogos e documentação."},
    "coord_ai": {"name": "Coordenador de Inteligência Artificial", "scope": "ML, DL, LLMs, RAG, agentes, destilação, MLOps e modelos próprios."},
    "coord_data": {"name": "Coordenador de Dados & Bancos", "scope": "Ciência de dados, ETL/ELT, SQL/NoSQL, modelagem e BI."},
    "coord_security": {"name": "Coordenador de Segurança & Antifraude", "scope": "AppSec, OWASP, Zero Trust, LGPD, detecção de fraudes e auditoria."},
    "coord_infra": {"name": "Coordenador de Infraestrutura, DevOps & Cloud", "scope": "Docker, Kubernetes, CI/CD, SRE, nuvem híbrida e sistemas operacionais."},
    "coord_hardware": {"name": "Coordenador de Hardware, IoT & Robótica", "scope": "Arquitetura de computadores, eletrônica, embarcados, sensores e robótica."},
    "coord_network": {"name": "Coordenador de Redes & Telecomunicações", "scope": "TCP/IP, DNS, roteamento, firewall, QoS e redes corporativas."},
    "coord_automation": {"name": "Coordenador de Automação & Integração", "scope": "APIs, filas, webhooks, RPA, workflows e integrações empresariais."},
    "coord_quality": {"name": "Coordenador de Qualidade & Governança", "scope": "QA automatizado, testes, revisão, ITIL, COBIT, Scrum e SLAs."},
    "coord_research": {"name": "Coordenador de Pesquisa & Tecnologias Emergentes", "scope": "Web3/Blockchain, computação quântica, neuromórfica, Digital Twins e evolução."},
}

LANGUAGES_CATALOG: dict[str, dict[str, Any]] = {
    "Python": {"paradigms": ["OO", "Funcional", "Scripting"], "best_for": ["ai", "data", "backend", "automation", "security", "cli"], "runtime": "python"},
    "JavaScript": {"paradigms": ["Event-Driven", "Funcional", "OO"], "best_for": ["web", "frontend", "backend", "fullstack"], "runtime": "node"},
    "TypeScript": {"paradigms": ["Tipagem Estática", "OO", "Funcional"], "best_for": ["web", "frontend", "backend", "fullstack", "enterprise"], "runtime": "node"},
    "Java": {"paradigms": ["OO"], "best_for": ["enterprise", "backend", "android", "microservices"], "runtime": "javac"},
    "C": {"paradigms": ["Procedural", "Baixo Nível"], "best_for": ["os", "kernel", "embedded", "hardware", "iot"], "runtime": "gcc"},
    "C++": {"paradigms": ["OO", "Sistemas", "Alta Performance"], "best_for": ["games", "graphics", "robotics", "embedded", "high_perf"], "runtime": "gcc"},
    "C#": {"paradigms": ["OO", "Funcional"], "best_for": ["enterprise", "desktop", "games", "backend", "windows"], "runtime": "dotnet"},
    "Go": {"paradigms": ["Concorrente", "Sistemas"], "best_for": ["cloud", "devops", "microservices", "network", "cli"], "runtime": "go"},
    "Rust": {"paradigms": ["Sistemas", "Memory-Safe"], "best_for": ["systems", "security", "webassembly", "high_perf", "cli"], "runtime": "rustc"},
    "PHP": {"paradigms": ["OO", "Web"], "best_for": ["web", "cms", "backend"], "runtime": "php"},
    "Ruby": {"paradigms": ["OO", "Produtividade"], "best_for": ["web", "prototyping", "automation"], "runtime": "ruby"},
    "Swift": {"paradigms": ["OO", "Protocol-Oriented"], "best_for": ["ios", "macos", "mobile"], "runtime": "swift"},
    "Kotlin": {"paradigms": ["OO", "Funcional"], "best_for": ["android", "mobile", "backend"], "runtime": "kotlinc"},
    "Dart": {"paradigms": ["OO", "Reativo"], "best_for": ["mobile", "flutter", "cross_platform"], "runtime": "flutter"},
    "R": {"paradigms": ["Estatístico", "Funcional"], "best_for": ["statistics", "data", "research"], "runtime": "Rscript"},
    "Julia": {"paradigms": ["Científico", "Alta Performance"], "best_for": ["scientific", "simulation", "ai"], "runtime": "julia"},
    "Scala": {"paradigms": ["Funcional", "OO"], "best_for": ["big_data", "spark", "distributed"], "runtime": "scala"},
    "Elixir": {"paradigms": ["Funcional", "Concorrente"], "best_for": ["realtime", "telecom", "distributed"], "runtime": "elixir"},
    "Erlang": {"paradigms": ["Funcional", "Tolerante a Falhas"], "best_for": ["telecom", "distributed", "messaging"], "runtime": "erl"},
    "Perl": {"paradigms": ["Scripting", "Texto"], "best_for": ["text_processing", "legacy_sysadmin"], "runtime": "perl"},
    "Lua": {"paradigms": ["Scripting Embarcado"], "best_for": ["games", "embedded", "nginx_scripting"], "runtime": "lua"},
    "Haskell": {"paradigms": ["Funcional Puro"], "best_for": ["compilers", "formal_verification", "finance"], "runtime": "ghc"},
    "Clojure": {"paradigms": ["Lisp", "Funcional"], "best_for": ["data", "concurrency", "jvm"], "runtime": "clojure"},
    "Objective-C": {"paradigms": ["OO"], "best_for": ["legacy_ios", "macos"], "runtime": "clang"},
    "Assembly": {"paradigms": ["Baixo Nível"], "best_for": ["firmware", "kernel", "reverse_engineering"], "runtime": "nasm"},
    "SQL": {"paradigms": ["Declarativo"], "best_for": ["database", "analytics", "etl", "reporting"], "runtime": "python"},
    "Bash": {"paradigms": ["Shell Scripting"], "best_for": ["linux", "devops", "automation"], "runtime": "bash"},
    "PowerShell": {"paradigms": ["Shell OO"], "best_for": ["windows", "devops", "automation"], "runtime": "powershell"},
    "MATLAB": {"paradigms": ["Numérico"], "best_for": ["control_systems", "signal_processing", "robotics"], "runtime": "matlab"},
    "Fortran": {"paradigms": ["Científico"], "best_for": ["hpc", "physics", "numerical"], "runtime": "gfortran"},
    "COBOL": {"paradigms": ["Procedural Corporativo"], "best_for": ["banking_legacy", "mainframe"], "runtime": "cobc"},
    "Solidity": {"paradigms": ["Smart Contracts"], "best_for": ["blockchain", "web3", "smart_contracts"], "runtime": "solc"},
    "Verilog": {"paradigms": ["HDL"], "best_for": ["hardware", "fpga", "asic"], "runtime": "iverilog"},
    "VHDL": {"paradigms": ["HDL"], "best_for": ["hardware", "fpga", "digital_electronics"], "runtime": "ghdl"},
}


DOMAINS_CATALOG: list[DomainDefinition] = [
    DomainDefinition("D01", "ENG_SOFTWARE", "Engenharia de Software", "coord_software", ("arquitetura", "solid", "clean", "ddd", "refator", "sistema", "microserv"), ("python", "git"), ("dev_engine/orchestrator.py", "skills/universal_project_generator.py"), ("Arquitetura", "Scaffolding", "Refatoração", "Git", "Release")),
    DomainDefinition("D02", "LINGUAGENS", "Linguagens de Programação (34+)", "coord_software", ("python", "javascript", "typescript", "java", "rust", "go", "c#", "c++", "php", "sql", "solidity", "linguagem"), ("python", "node"), ("skills/universal_project_generator.py", "ute/registry.py"), ("Seleção justificada entre 34 linguagens", "Geração de projetos multi-linguagem")),
    DomainDefinition("D03", "WEB", "Desenvolvimento Web", "coord_software", ("site", "web", "html", "css", "react", "next", "vue", "angular", "fastapi", "express", "pwa", "saas"), ("python", "node"), ("dev_engine/agents.py", "skills/web_ui.py", "skills/universal_project_generator.py"), ("Frontend PWA", "APIs REST", "Multi-tenant", "SSR/SSG")),
    DomainDefinition("D04", "MOBILE", "Desenvolvimento Mobile", "coord_software", ("mobile", "android", "ios", "flutter", "react native", "kotlin", "swift", "maui"), ("flutter",), ("dev_engine/agents.py", "skills/universal_project_generator.py"), ("Scaffolding Flutter", "Offline Sync", "Integração API")),
    DomainDefinition("D05", "DESKTOP", "Desenvolvimento Desktop", "coord_software", ("desktop", "windows", "linux", "macos", "electron", "tauri", "tkinter", "executavel", "instalador"), ("python",), ("skills/desktop_window.py", "build_exe.py", "build_portable.py"), ("App Desktop Nativo", "Executáveis Win32 .exe", "Pacote portátil .pyz")),
    DomainDefinition("D06", "IA", "Inteligência Artificial", "coord_ai", ("ia", "ai", "ml", "deep learning", "llm", "rag", "fine-tuning", "embedding", "agente", "neural", "voz"), ("python",), ("skills/persistent_checkpoint_store.py", "skills/auto_training_orchestrator_v6.py", "skills/hybrid_model_orchestrator.py"), ("MLP Backprop+Adam+EWC", "Auto-Treino Promotion Gate", "Orquestração 20 modelos", "Destilação")),
    DomainDefinition("D07", "DADOS", "Ciência e Engenharia de Dados", "coord_data", ("dados", "etl", "elt", "analytics", "estatistica", "estatística", "bi", "warehouse", "lakehouse", "spark", "pandas"), ("python",), ("skills/reasoning_engine.py", "skills/online_autonomous_research_engine.py"), ("Análise estatística", "Pipelines ETL locais", "Modelagem dimensional")),
    DomainDefinition("D08", "BANCO_DADOS", "Banco de Dados", "coord_data", ("banco", "sql", "postgresql", "mysql", "sqlite", "mongodb", "redis", "migra", "indice", "backup"), ("python",), ("dev_engine/agents.py", "skills/production_readiness_engine.py"), ("DDL/Migrações", "SQLite WAL + Backup SHA-256", "Integridade referencial")),
    DomainDefinition("D09", "CIBERSEGURANCA", "Cibersegurança", "coord_security", ("seguranca", "segurança", "owasp", "firewall", "zero trust", "lgpd", "criptograf", "auditoria", "vulnerabilidade", "soc"), ("python",), ("skills/cyber_shield.py", "skills/autonomous_cyber_defense.py", "skills/safety_guard.py", "skills/commercial_compliance_copilot.py"), ("Auditoria AST", "WAF + FIM SHA-256", "Compliance LGPD", "Anti-SSRF/CSRF"), constraints="Operações ofensivas restritas estritamente a ambientes autorizados."),
    DomainDefinition("D10", "ANTIFRAUDE", "Prevenção a Fraudes e Riscos", "coord_security", ("fraude", "risco", "anomalia", "scoring", "transacional", "comportamental", "antifraude"), ("python",), ("skills/commercial_compliance_copilot.py", "ute/universal_engine.py"), ("Motor de regras & Scoring de risco", "Detecção de anomalias", "Explicabilidade")),
    DomainDefinition("D11", "DEVOPS_SRE", "DevOps, SRE e Infraestrutura", "coord_infra", ("devops", "sre", "docker", "kubernetes", "ci/cd", "github actions", "nginx", "terraform", "ansible", "rollback", "prometheus"), ("git", "docker"), ("skills/production_readiness_engine.py", "dev_engine/agents.py"), ("Probes /api/ready", "Prometheus /metrics", "CI/CD GitHub Actions", "Backup & Rollback")),
    DomainDefinition("D12", "CLOUD", "Computação em Nuvem", "coord_infra", ("cloud", "nuvem", "aws", "azure", "gcp", "cloudflare", "serverless", "finops", "multi-cloud"), ("docker",), ("docs/RUNBOOK_PRODUCAO.md", "docker-compose.prod.yml"), ("Arquitetura híbrida local+cloud", "Contêineres endurecidos", "FinOps")),
    DomainDefinition("D13", "REDES", "Redes e Telecomunicações", "coord_network", ("rede", "tcp", "ip", "dns", "dhcp", "vlan", "vpn", "proxy", "load balancer", "wifi", "qos", "fibra"), ("python",), ("skills/cyber_shield.py", "deploy/nginx-onix.conf"), ("Proxy reverso", "Bloqueio VPN/Tor", "Diagnóstico TCP/IP")),
    DomainDefinition("D14", "SISTEMAS_OP", "Sistemas Operacionais", "coord_infra", ("sistema operacional", "windows", "linux", "macos", "kernel", "processo", "memoria", "shell", "powershell", "bash"), ("python",), ("skills/hardware_profile.py", "deploy/start_production.ps1", "deploy/onix-production.service"), ("Automação PowerShell/systemd", "Gestão de prioridade/processos", "Diagnóstico de SO")),
    DomainDefinition("D15", "HARDWARE", "Hardware e Eletrônica", "coord_hardware", ("hardware", "cpu", "gpu", "ram", "ssd", "eletronica", "eletrônica", "circuito", "bios", "uefi", "firmware"), ("python",), ("skills/hardware_profile.py",), ("Inventário real de hardware", "Análise térmica/memória", "Compatibilidade")),
    DomainDefinition("D16", "IOT_EMBARCADOS", "IoT e Sistemas Embarcados", "coord_hardware", ("iot", "arduino", "esp32", "raspberry", "stm32", "micropython", "mqtt", "ble", "lora", "sensor", "embarcado"), ("python",), ("ute/registry.py",), ("Arquitetura IoT/MQTT", "Telemetria Edge", "Scaffolding MicroPython")),
    DomainDefinition("D17", "ROBOTICA", "Robótica e Automação", "coord_hardware", ("robotica", "robótica", "ros", "slam", "plc", "scada", "rpa", "controle", "atuador"), ("python",), ("ute/registry.py",), ("Arquitetura ROS2/SLAM", "Integração IA + Sensores", "Automação RPA")),
    DomainDefinition("D18", "JOGOS", "Desenvolvimento de Jogos", "coord_software", ("jogo", "game", "unity", "unreal", "godot", "gdscript", "npc", "shader", "vr", "ar", "multiplayer"), ("python",), ("ute/registry.py",), ("Game Design", "Arquitetura de loops/física/NPC", "Scaffolding")),
    DomainDefinition("D19", "GRAFICA_DESIGN", "Computação Gráfica e Design Digital", "coord_software", ("3d", "webgl", "webgpu", "three.js", "blender", "opengl", "vulkan", "cad", "design system", "ui", "ux"), ("node",), ("skills/neural_map_visualizer.py",), ("Renderização WebGL GPU", "Design Systems responsivos", "Visualização interativa")),
    DomainDefinition("D20", "AUTOMACAO", "Automação e Integração de Sistemas", "coord_automation", ("automacao", "automação", "webhook", "grpc", "kafka", "rabbitmq", "n8n", "erp", "crm", "workflow", "integracao"), ("python",), ("skills/online_autonomous_research_engine.py", "dev_engine/orchestrator.py"), ("Orquestração de workflows", "Integrações API/Webhook", "Automação documental")),
    DomainDefinition("D21", "QUALIDADE_QA", "Qualidade e Testes", "coord_quality", ("qa", "teste", "unitario", "integra", "regressao", "carga", "estresse", "acessibilidade", "playwright", "pytest"), ("python",), ("dev_engine/agents.py", "tests/test_onix_integration.py", "tests/test_dev_engine_acceptance.py"), ("Testes unitários/integração/aceitação", "Debugger automático", "Revisão de código")),
    DomainDefinition("D22", "GOVERNANCA_TI", "Gestão e Governança de TI", "coord_quality", ("itil", "cobit", "scrum", "kanban", "pmbok", "sla", "compliance", "governanca", "governança", "continuidade"), ("python",), ("docs/RUNBOOK_PRODUCAO.md", "docs/PROPRIEDADE_INTELECTUAL_E_ARQUITETURA.md"), ("Runbooks SRE", "Gestão de riscos/SLAs", "Auditoria e Compliance")),
    DomainDefinition("D23", "BLOCKCHAIN_WEB3", "Blockchain e Web3", "coord_research", ("blockchain", "web3", "smart contract", "solidity", "ethereum", "hyperledger", "dapp", "tokeniza"), ("solc",), ("ute/registry.py",), ("Arquitetura Smart Contracts", "Checklist de auditoria Solidity", "Criptografia aplicada")),
    DomainDefinition("D24", "EMERGENTES", "Tecnologias Emergentes e Pesquisa", "coord_research", ("quantica", "quântica", "neuromorfica", "edge ai", "digital twin", "pesquisa", "emergente", "paradigma"), ("python",), ("ute/tech_evolution_engine.py", "skills/online_autonomous_research_engine.py"), ("Pesquisa online 10 fontes", "Avaliação segura de novas tecnologias", "Prototipagem")),
    DomainDefinition("D25", "EDUCACAO_DOCS", "ONIX EDUCA — Educação, Didática & Documentação", "coord_software", ("educacao", "educação", "aula", "apostila", "bncc", "prova", "simulado", "curso", "documentacao", "documentação", "manual", "tutorial", "trilha", "readme", "ensinar"), ("python",), ("educa/orchestrator.py", "dev_engine/agents.py", "skills/online_autonomous_research_engine.py"), ("ONIX EDUCA 15 Agentes", "7 Níveis + 12 Áreas", "Exportação MD/HTML/DOCX/CSV/SCORM", "DUA & Acessibilidade")),
]


class UniversalDomainRegistry:
    """Registro extensível de domínios: permite adicionar novas especialidades em runtime sem alterar o núcleo."""

    def __init__(self) -> None:
        self._domains: dict[str, DomainDefinition] = {d.domain_id: d for d in DOMAINS_CATALOG}

    def register_domain(self, domain: DomainDefinition) -> None:
        self._domains[domain.domain_id] = domain

    def list_domains(self) -> list[DomainDefinition]:
        return list(self._domains.values())

    def get(self, domain_id: str) -> DomainDefinition | None:
        return self._domains.get(domain_id)

    def identificar_dominios(self, texto: str, top_k: int = 4) -> list[DomainDefinition]:
        low = (texto or "").lower()
        scored: list[tuple[int, DomainDefinition]] = []
        for dom in self._domains.values():
            hits = sum(
                1
                for kw in dom.keywords
                if (bool(re.search(rf"\b{re.escape(kw)}\b", low)) if len(kw) <= 4 else (kw in low))
            )
            if hits > 0:
                scored.append((hits, dom))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        if not scored:
            return [self._domains["D01"]]
        return [d for _, d in scored[: max(1, top_k)]]


def selecionar_linguagem_ideal(requisito: str) -> dict[str, Any]:
    """Seleciona a linguagem mais adequada dentre as 34 catalogadas com justificativa técnica."""
    low = (requisito or "").lower()
    regras = [
        (("smart contract", "blockchain", "ethereum", "web3"), "Solidity", "Padrão de mercado para contratos inteligentes EVM com ferramentas formais de auditoria."),
        (("fpga", "asic", "circuito digital"), "Verilog", "Linguagem HDL padrão para síntese e simulação de hardware digital."),
        (("ios", "iphone", "macos nativo"), "Swift", "Linguagem nativa Apple com segurança de memória e máximo desempenho em iOS/macOS."),
        (("android", "kotlin"), "Kotlin", "Linguagem oficial recomendada para Android com null-safety e corrotinas."),
        (("mobile", "multiplataforma", "flutter"), "Dart", "Base do Flutter para compilação nativa única Android/iOS/Desktop/Web."),
        (("jogo", "unreal", "shader", "vulkan", "3d"), "C++", "Controle determinístico de memória e máxima performance gráfica/física."),
        (("kernel", "driver", "microcontrolador", "esp32", "stm32"), "C", "Acesso direto a registradores/hardware com overhead mínimo."),
        (("alta performance", "memory-safe", "webassembly", "sistema critico"), "Rust", "Segurança de memória em tempo de compilação sem garbage collector."),
        (("microservico", "cloud", "kubernetes", "concorrencia", "rede"), "Go", "Goroutines leves, binário estático único e excelente ecossistema cloud-native."),
        (("frontend", "react", "next", "angular", "web app", "site"), "TypeScript", "Tipagem estática sobre JavaScript garantindo manutenibilidade em aplicações Web."),
        (("banco de dados", "consulta", "analytics", "olap"), "SQL", "Linguagem declarativa otimizada pelos planejadores de consulta relacionais."),
        (("ia", "machine learning", "dados", "etl", "automacao", "api", "fraude"), "Python", "Ecossistema líder em IA, Ciência de Dados, Automação e prototipagem rápida segura."),
    ]
    for kws, lang, just in regras:
        if any((re.search(rf"\b{re.escape(kw)}\b", low) if len(kw) <= 4 else (kw in low)) for kw in kws):
            return {"language": lang, "justification": just, "metadata": LANGUAGES_CATALOG[lang], "languages_supported_total": len(LANGUAGES_CATALOG)}
    return {
        "language": "Python",
        "justification": "Equilíbrio ideal entre produtividade, legibilidade, ecossistema de testes e interoperabilidade.",
        "metadata": LANGUAGES_CATALOG["Python"],
        "languages_supported_total": len(LANGUAGES_CATALOG),
    }
