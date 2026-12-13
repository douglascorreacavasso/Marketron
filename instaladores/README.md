# Instaladores

O Marketron roda direto do código com Python 3.10+. Para gerar executáveis:

## Windows

```bat
python -m venv .venv
.venv\Scripts\pip install pillow pywebview pyinstaller
.venv\Scripts\pyinstaller --noconfirm --windowed --name Marketron ^
  --add-data "marketron/interface;marketron/interface" ^
  --add-data "biblioteca;biblioteca" ^
  --add-data "identidade_visual;identidade_visual" ^
  --icon identidade_visual/marketron.ico run_marketron.py
```

O resultado fica em `dist/Marketron/`.

## Linux

```bash
python3 -m venv .venv
.venv/bin/pip install pillow pywebview pyinstaller
.venv/bin/pyinstaller --noconfirm --windowed --name Marketron \
  --add-data "marketron/interface:marketron/interface" \
  --add-data "biblioteca:biblioteca" \
  --add-data "identidade_visual:identidade_visual" \
  --icon identidade_visual/logo.png run_marketron.py
```

Para um pacote `.deb` ou AppImage, use o conteúdo de `dist/Marketron/` como raiz do pacote.

## macOS

```bash
python3 -m venv .venv
.venv/bin/pip install pillow pywebview pyinstaller
.venv/bin/pyinstaller --noconfirm --windowed --name Marketron \
  --add-data "marketron/interface:marketron/interface" \
  --add-data "biblioteca:biblioteca" \
  --add-data "identidade_visual:identidade_visual" \
  --icon identidade_visual/logo.png run_marketron.py
```

O bundle sai em `dist/Marketron.app`.

> Os executáveis não são versionados neste repositório (peso e assinatura). Gere os seus com os
> comandos acima; a distribuição deve respeitar as licenças de Pillow, FFmpeg e das fontes usadas.
