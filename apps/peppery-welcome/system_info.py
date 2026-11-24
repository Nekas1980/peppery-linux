"""Leitura segura de dados do sistema para o painel Peppery (sem root)."""

from __future__ import annotations

import getpass
import platform
import shutil
import socket
from datetime import datetime
from pathlib import Path


def _format_bytes(size: int) -> str:
    gib = size / (1024**3)
    return f"{gib:.1f} GiB"


def _cpu_model() -> str:
    cpuinfo = Path('/proc/cpuinfo')
    if cpuinfo.exists():
        try:
            for line in cpuinfo.read_text(encoding='utf-8', errors='replace').splitlines():
                if line.lower().startswith('model name') and ':' in line:
                    return line.split(':', 1)[1].strip()
        except OSError:
            pass
    return platform.processor() or 'Não identificado'


def _total_ram() -> str:
    meminfo = Path('/proc/meminfo')
    if meminfo.exists():
        try:
            for line in meminfo.read_text(encoding='utf-8', errors='replace').splitlines():
                if line.startswith('MemTotal:'):
                    kib = int(line.split()[1])
                    return _format_bytes(kib * 1024)
        except (OSError, ValueError, IndexError):
            pass
    return 'Não identificado'


def _distro() -> str:
    try:
        return platform.freedesktop_os_release().get('PRETTY_NAME', 'Linux')
    except (OSError, AttributeError):
        return platform.system()


def read_system() -> dict[str, str]:
    """Retorna valores reais do anfitrião onde a app está em execução."""
    try:
        disk = _format_bytes(shutil.disk_usage(Path.home()).total)
    except OSError:
        disk = 'Não identificado'

    return {
        'Distribuição base': _distro(),
        'Versão Peppery': _peppery_version(),
        'Dispositivo': socket.gethostname(),
        'Utilizador': getpass.getuser(),
        'Diretório': str(Path.home()),
        'Shell': Path('/bin/bash').name if Path('/bin/bash').exists() else 'Desconhecida',
        'CPU': _cpu_model(),
        'RAM': _total_ram(),
        'Armazenamento': disk,
        'Kernel': platform.release(),
        'Hora': datetime.now().strftime('%H:%M'),
    }


def _peppery_version() -> str:
    release = Path('/etc/peppery-release')
    if release.exists():
        try:
            for line in release.read_text(encoding='utf-8').splitlines():
                if line.startswith('VERSION='):
                    return line.partition('=')[2].strip().strip('"')
        except OSError:
            pass
    # A aplicação pode ser testada num Linux convencional sem fingir que já é Peppery.
    return '0.1-dev (protótipo)'
