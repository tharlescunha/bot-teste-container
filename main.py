"""Bot de teste do modo container (Regente). Nao toca em nenhum sistema nem usa credencial.

Mostra, no log da task, o que o container enxerga (usuario, limites de memoria e processos, sistema de arquivos
somente leitura, pasta de entrada) e manda quadros de tela com maestro.frame(). Dura cerca de 60 s para dar tempo
de ver o container na aba Containers e de testar o botao Parar.
"""
from __future__ import annotations

import os
import platform
import struct
import time
import zlib
from pathlib import Path

from maestro import Maestro

maestro = Maestro()


def _png(width: int, height: int, shade: int) -> bytes:
    """PNG colorido simples (sem biblioteca): o fundo muda a cada etapa, assim o painel mostra que o quadro mudou."""
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw += bytes(((x * 255 // width + shade) % 256, (y * 255 // height) % 256, (160 - shade) % 256))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )


def _read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return "indisponivel"


def _can_write(directory: str) -> str:
    try:
        probe = Path(directory) / ".teste_escrita"
        probe.write_text("x")
        probe.unlink()
        return "SIM"
    except OSError:
        return "nao"


def main() -> None:
    total = 4
    maestro.step(1, total, "O que o container enxerga")
    maestro.info("Sistema", python=platform.python_version(), sistema=platform.platform())
    maestro.info("Usuario no container", uid=getattr(os, "getuid", lambda: "n/a")(), gid=getattr(os, "getgid", lambda: "n/a")())
    maestro.info("Limites do cgroup", memoria_max=_read("/sys/fs/cgroup/memory.max"), processos_max=_read("/sys/fs/cgroup/pids.max"))
    maestro.info("Pode escrever em / ?", resposta=_can_write("/"))
    out_dir = os.environ.get("ORKAFLOW_OUT_DIR", "")
    maestro.info("Pasta de saida (out/)", caminho=out_dir or "nao definida", escrita=_can_write(out_dir) if out_dir else "-")
    task_file = os.environ.get("ORKAFLOW_TASK_FILE", "")
    maestro.info("Pasta de entrada (in/)", escrita=_can_write(str(Path(task_file).parent)) if task_file else "-")
    maestro.info("Variaveis sensiveis visiveis", nomes=[k for k in os.environ if any(t in k.upper() for t in ("TOKEN", "PASSWORD", "SENHA", "SECRET"))])

    for step in range(2, total + 1):
        maestro.step(step, total, f"Trabalhando ({step - 1}/{total - 1})")
        maestro.frame(_png(320, 180, shade=step * 50))
        for _ in range(20):
            time.sleep(1)
            maestro.heartbeat()
            if maestro.stop_requested:
                maestro.warning("Parada pedida: encerrando")
                return
        maestro.info(f"Etapa {step} concluida")

    maestro.success("Teste de container concluido", result={"etapas": total})


if __name__ == "__main__":
    with maestro:
        main()
