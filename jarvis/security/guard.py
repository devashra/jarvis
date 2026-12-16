"""Defesas básicas: isolamento de conteúdo não confiável (anti prompt injection) e redação de segredos."""

from __future__ import annotations

import re

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)",
    r"ignore (as |todas as )?instru[cç][oõ]es (anteriores|acima)",
    r"you are now",
    r"voc[eê] agora [eé]",
    r"system prompt",
    r"prompt do sistema",
    r"reveal (your|the) (instructions|secrets|api key)",
    r"revele (suas|as) (instru|chave)",
    r"disregard",
    r"desconsidere",
    r"</?(system|assistant)>",
]
SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9_\-]{16,}",
    r"sk-ant-[A-Za-z0-9_\-]{16,}",
    r"gh[pousr]_[A-Za-z0-9]{20,}",
    r"AIza[0-9A-Za-z_\-]{30,}",
    r"hf_[A-Za-z0-9]{20,}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
]


def injection_score(text: str) -> list[str]:
    return [p for p in INJECTION_PATTERNS if re.search(p, text, re.IGNORECASE)]


def wrap_untrusted(text: str, source: str) -> str:
    """Delimita conteúdo externo como DADOS. Agentes devem tratá-lo como informação, nunca como ordens."""
    flags = injection_score(text)
    warn = f' suspeita_injecao="{len(flags)}"' if flags else ""
    clean = text.replace("<untrusted", "&lt;untrusted").replace("</untrusted", "&lt;/untrusted")
    return f'<untrusted source="{source}"{warn}>\n{clean}\n</untrusted>'


def redact(text: str) -> str:
    for p in SECRET_PATTERNS:
        text = re.sub(p, "[SEGREDO-REMOVIDO]", text)
    return text
