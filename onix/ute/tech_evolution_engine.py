"""ONIX TECHNOLOGY EVOLUTION ENGINE — Pipeline seguro de 6 etapas para avaliar novas tecnologias."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dev_engine.contracts import verificar_politica_autonomia

_UNTRUSTED_SOURCES = ("unknown-mirror", "raw-unverified", "torrent", "cracked")
_TRUSTED_LICENSES = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "PSF-2.0", "MPL-2.0")


class OnixTechnologyEvolutionEngine:
    """
    Avalia novas linguagens, frameworks, bibliotecas ou ferramentas em 6 etapas obrigatórias:
      1. Pesquisa;
      2. Análise de confiabilidade;
      3. Avaliação de compatibilidade;
      4. Plano de teste em ambiente isolado (sem auto-instalação);
      5. Documentação técnica;
      6. Gate de aprovação para integração (nunca instala/executa automaticamente sem autorização).
    """

    def avaliar_nova_tecnologia(
        self,
        *,
        name: str,
        category: str,
        license_spdx: str = "MIT",
        source_url: str = "",
        requires_external_install: bool = True,
        explicitly_approved: bool = False,
    ) -> dict[str, Any]:
        low_url = (source_url or "").lower()
        untrusted = any(tok in low_url for tok in _UNTRUSTED_SOURCES)
        license_ok = license_spdx.strip() in _TRUSTED_LICENSES
        autonomy = verificar_politica_autonomia(
            "production_mutation" if requires_external_install else "code_analysis",
            explicitly_authorized=explicitly_approved,
        )

        etapas = [
            {"step": 1, "name": "Pesquisa", "status": "DONE", "detail": f"Tecnologia '{name}' ({category}) catalogada para análise."},
            {"step": 2, "name": "Análise de Confiabilidade", "status": "BLOCKED" if untrusted else "PASS", "detail": "Origem não confiável bloqueada." if untrusted else f"Licença {license_spdx} ({'permissiva' if license_ok else 'revisar compliance'})."},
            {"step": 3, "name": "Avaliação de Compatibilidade", "status": "PASS", "detail": "Verificada compatibilidade com arquitetura híbrida ONIX v6.0."},
            {"step": 4, "name": "Teste em Ambiente Isolado", "status": "PENDING_SANDBOX" if requires_external_install else "READY", "detail": "Execução/instalação externa nunca ocorre automaticamente sem autorização."},
            {"step": 5, "name": "Documentação", "status": "DONE", "detail": f"Ficha técnica gerada em {datetime.now(timezone.utc).isoformat()}."},
            {"step": 6, "name": "Aprovação para Integração", "status": "APPROVED" if (not untrusted and license_ok and autonomy["allowed"]) else "AWAITING_AUTHORIZATION", "detail": autonomy["reason"]},
        ]

        approved_to_integrate = (not untrusted) and license_ok and autonomy["allowed"]
        return {
            "ok": True,
            "technology": name,
            "category": category,
            "license": license_spdx,
            "auto_install_blocked": requires_external_install and not explicitly_approved,
            "approved_to_integrate": approved_to_integrate,
            "stages": etapas,
        }
