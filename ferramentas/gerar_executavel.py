"""Gera o executável do Marketron com ícone e janela nativa.

Uso (Windows):
    python ferramentas/gerar_executavel.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
AMBIENTE = RAIZ / ".venv-build"


def python_do_ambiente() -> Path:
    if os.name == "nt":
        return AMBIENTE / "Scripts" / "python.exe"
    return AMBIENTE / "bin" / "python"


def garantir_ambiente() -> Path:
    executavel = python_do_ambiente()
    if not executavel.exists():
        print("Criando ambiente de empacotamento (.venv-build)...")
        venv.EnvBuilder(with_pip=True).create(AMBIENTE)
    return executavel


def instalar(python: Path) -> None:
    print("Instalando dependências de build...")
    subprocess.run([str(python), "-m", "pip", "install", "--upgrade", "pip"],
                   cwd=RAIZ, check=False)
    subprocess.run(
        [str(python), "-m", "pip", "install", "pillow", "pywebview", "pyinstaller"],
        cwd=RAIZ, check=True,
    )


def empacotar(python: Path) -> Path:
    separador = ";" if os.name == "nt" else ":"
    print("Gerando o executável...")
    comando = [
        str(python), "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "Marketron",
        "--icon", str(RAIZ / "identidade_visual" / "marketron.ico"),
        "--add-data", f"{RAIZ / 'marketron' / 'interface'}{separador}marketron/interface",
        "--add-data", f"{RAIZ / 'marketron' / 'cain24'}{separador}marketron/cain24",
        "--add-data", f"{RAIZ / 'biblioteca'}{separador}biblioteca",
        "--add-data", f"{RAIZ / 'identidade_visual'}{separador}identidade_visual",
        "--hidden-import", "clr",
        "--collect-all", "webview",
        str(RAIZ / "run_marketron.py"),
    ]
    subprocess.run(comando, cwd=RAIZ, check=True)
    gerado = RAIZ / "dist" / "Marketron.exe"
    if os.name != "nt":
        gerado = RAIZ / "dist" / "Marketron"
    if not gerado.exists():
        raise SystemExit("O executável não foi gerado.")
    return gerado


def principal() -> int:
    python = garantir_ambiente()
    instalar(python)
    gerado = empacotar(python)
    if os.name == "nt":
        destino = RAIZ / "Marketron.exe"
        shutil.copy2(gerado, destino)
        print(f"\nPronto: {destino}")
    else:
        print(f"\nPronto: {gerado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
