#!/usr/bin/env python3
"""Peppery Welcome — ecrã de boas-vindas no terminal (MOTD).

Reproduz, em texto/ANSI, o mockup `assets/peppery-concept-pc.png`:
banner PEPPERY, painel [ SISTEMA ] e menu [ AÇÕES RÁPIDAS ]. Pensado para
correr uma vez por sessão (login SSH ou consola), não em cada subshell.

Um terminal não mostra PNGs: a réplica em pixel exato fica reservada à
app gráfica (`peppery_welcome.py`, GTK 4). Este ficheiro aproxima o mesmo
layout e as mesmas cores em ANSI puro, para que apareça já no arranque,
antes de qualquer ambiente gráfico.

Sem dependências fora da biblioteca padrão. Não precisa de root para
correr (lê /proc e /etc, nunca escreve).
"""

from __future__ import annotations

import re
import shutil
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from system_info import read_system  # noqa: E402

RESET = "\033[0m"
BOLD = "\033[1m"
GREEN = "\033[92m"
RED = "\033[91m"
DIM = "\033[2m"

MIN_WIDTH = 78

# Letras largas usadas no banner "PEPPERY" (5 linhas por letra, 6 colunas).
_FONT = {
    "P": ["#####.", "#....#", "#####.", "#.....", "#....."],
    "E": ["######", "#.....", "####..", "#.....", "######"],
    "R": ["#####.", "#....#", "#####.", "#..#..", "#...#."],
    "Y": ["#...#.", ".#.#..", "..#...", "..#...", "..#..."],
}

# Ordem e ícones tal como no mockup (assets/peppery-concept-pc.png).
_FIELD_ORDER = [
    ("Distribuição base", "🌶", "Distro"),
    ("Versão Peppery", "⚙", "Versão"),
    ("Shell", ">_", "Shell"),
    ("Dispositivo", "🖥", "Dispositivo"),
    ("Utilizador", "👤", "Utilizador"),
    ("Diretório", "📁", "Diretório"),
    ("CPU", "🧠", "CPU"),
    ("RAM", "🗄", "RAM"),
    ("Armazenamento", "💾", "Armazenamento"),
    ("Kernel", "🐧", "Kernel"),
    ("Hora", "🕐", "Hora"),
]

_ACTIONS = [
    ("Atualizar o sistema", "sudo apt update && sudo apt upgrade"),
    ("Instalar um pacote", "sudo apt install <pacote>"),
    ("Acessar Downloads", "cd ~/Downloads"),
    ("Ver perfis de segurança", "bash scripts/peppery-profile.sh list"),
    ("Sair", "exit"),
]


def _banner_lines() -> list[str]:
    word = "PEPPERY"
    rows = ["" for _ in range(5)]
    for letter in word:
        glyph = _FONT[letter]
        for i in range(5):
            rows[i] += glyph[i] + " "
    return [row.replace("#", "█").replace(".", " ") for row in rows]


def _mascot_lines() -> list[str]:
    # Pimenta estilizada com óculos escuros — aproximação em ASCII do
    # mascote (assets/peppery-mascot.png), não uma cópia pixel a pixel.
    return [
        "     .-=====-.",
        "    /   _   _  \\",
        "   |  (o)_(o)  |   <- óculos",
        "    \\    ‾    /",
        "     '-.___.-'",
        "        | |",
        "       (   )",
        "      (     )",
        "       (   )",
        "      (     )",
        "       '-|-'",
        "         |",
    ]


def _char_width(ch: str) -> int:
    """Largura de uma coluna de terminal: a maioria dos emojis ocupa 2."""
    if unicodedata.combining(ch):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    cp = ord(ch)
    if 0x1F300 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF:
        return 2
    return 1


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _display_width(text: str) -> int:
    # Os códigos ANSI de cor não ocupam coluna nenhuma no terminal.
    return sum(_char_width(ch) for ch in _ANSI_RE.sub("", text))


def _wrap(text: str, width: int) -> list[str]:
    if _display_width(text) <= width:
        return [text]
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if _display_width(candidate) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def _box(title: str, body_lines: list[str], width: int, color: str = GREEN) -> list[str]:
    inner = width - 2
    out = [f"{color}┌─[ {title} ]" + "─" * max(0, inner - len(title) - 5) + f"┐{RESET}"]
    for line in body_lines:
        for wrapped in _wrap(line, inner - 2):
            padding = inner - 2 - _display_width(wrapped)
            out.append(f"{color}│{RESET} {wrapped}{' ' * max(0, padding)} {color}│{RESET}")
    out.append(f"{color}└" + "─" * inner + f"┘{RESET}")
    return out


def render(width: int | None = None) -> str:
    cols = width or shutil.get_terminal_size(fallback=(MIN_WIDTH, 24)).columns
    cols = max(MIN_WIDTH, min(cols, 110))

    lines: list[str] = ["", ""]

    for row in _banner_lines():
        lines.append(f"  {RED}{BOLD}{row}{RESET}")
    lines.append(f"  {RED}{BOLD}PEPPERY™{RESET}  {GREEN}> SMALL   > HOT   > POWERFUL{RESET}")
    lines.append(f"  {GREEN}{BOLD}Peppery Linux — Seu OS Apimentado!{RESET}")
    lines.append("")

    system = read_system()
    info_lines = [
        f"{icon}  {label:<14}: {system.get(key, 'Não identificado')}"
        for key, icon, label in _FIELD_ORDER
    ]
    lines.extend(_box("SISTEMA", info_lines, cols))
    lines.append("")
    lines.append(f"  {BOLD}Mais que um sistema. É um tempero para as tuas ideias!{RESET}")
    lines.append("")

    action_lines = [
        f"[{i}] {name:<26}{DIM}{command}{RESET}"
        for i, (name, command) in enumerate(_ACTIONS, start=1)
    ]
    lines.extend(_box("AÇÕES RÁPIDAS", action_lines, cols, color=RED))
    lines.append("")
    lines.append(f"  {DIM}\"Código é melhor com pimenta.\" — Peppery Linux{RESET}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    if not sys.stdout.isatty() and "--force" not in sys.argv:
        # update-motd.d corre fora de um TTY interativo em alguns contextos
        # (ex.: `sshd` a montar o banner); imprime à mesma, só sem ANSI.
        pass
    print(render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
