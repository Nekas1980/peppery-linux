#!/usr/bin/env python3
"""Verifica se as opções pedidas nos fragmentos Peppery ficaram no .config final.

O Kconfig ignora em silêncio opções cujas dependências não estão satisfeitas
ou que deixaram de existir numa nova versão do kernel. Este script compara
cada opção dos fragmentos com o .config gerado e falha se alguma não ficou
como pedido, para que nenhuma proteção "desapareça" sem darmos por isso.

Uso:
    verify_config.py --lint FRAGMENTO...           (só valida a sintaxe)
    verify_config.py CONFIG_FINAL FRAGMENTO...     (compara com o .config)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SET_RE = re.compile(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$")
UNSET_RE = re.compile(r"^# (CONFIG_[A-Za-z0-9_]+) is not set$")


def parse(path: Path, strict: bool) -> dict[str, str]:
    """Devolve {OPÇÃO: valor}; 'n' representa 'is not set'."""
    values: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        unset = UNSET_RE.match(line)
        if unset:
            values[unset.group(1)] = "n"
            continue
        if line.startswith("#"):
            continue
        match = SET_RE.match(line)
        if match:
            values[match.group(1)] = match.group(2)
        elif strict:
            raise SystemExit(f"{path}:{number}: linha inválida: {raw!r}")
    return values


def lint(fragments: list[Path]) -> int:
    seen: dict[str, tuple[Path, str]] = {}
    errors = 0
    for fragment in fragments:
        for option, value in parse(fragment, strict=True).items():
            if option in seen and seen[option][1] != value:
                other, other_value = seen[option]
                print(f"  ERRO {option}: {other.name}={other_value} vs {fragment.name}={value}")
                errors += 1
            seen[option] = (fragment, value)
        print(f"  OK   {fragment}")
    return 1 if errors else 0


def verify(final_config: Path, fragments: list[Path]) -> int:
    final = parse(final_config, strict=False)
    total = 0
    problems: list[str] = []
    for fragment in fragments:
        for option, wanted in parse(fragment, strict=True).items():
            total += 1
            actual = final.get(option, "n")
            if actual != wanted:
                problems.append(
                    f"  {fragment.name:<24} {option}: pedido={wanted} final={actual}"
                )
    if problems:
        print(f"[Peppery] {len(problems)} de {total} opções não ficaram como pedido:")
        print("\n".join(problems))
        print("\nVerifica as dependências com: make O=<obj> menuconfig  (tecla / para procurar)")
        return 1
    print(f"[Peppery] Configuração verificada: {total} opções conferidas, 0 divergências.")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) >= 3 and argv[1] == "--lint":
        return lint([Path(a) for a in argv[2:]])
    if len(argv) >= 3:
        return verify(Path(argv[1]), [Path(a) for a in argv[2:]])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
