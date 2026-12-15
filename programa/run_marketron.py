"""Iniciador do MARKETRON — executável Windows com janela própria e ícone.

Uso:
    python run_marketron.py                # abre a janela do programa
    python run_marketron.py --web          # só o servidor, para abrir no navegador
    python run_marketron.py --autoteste    # verifica o programa inteiro sem janela
    python run_marketron.py --porta 8790   # outra porta local
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from marketron import APP_NOME, APP_SLOGAN, VERSAO, config  # noqa: E402
from marketron.core import db  # noqa: E402
from marketron.core.servidor import iniciar_em_segundo_plano  # noqa: E402

NAVEGADORES_APP = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def identificar_no_windows() -> None:
    """Faz o Windows tratar o programa como aplicativo próprio (ícone na barra)."""
    if config.plataforma() != "windows":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(config.APP_ID_WINDOWS)
    except Exception:  # noqa: BLE001 - sem isso o programa apenas perde o ícone agrupado
        pass


def porta_livre(preferida: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as teste:
        if teste.connect_ex(("127.0.0.1", preferida)) != 0:
            return preferida
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as teste:
        teste.bind(("127.0.0.1", 0))
        return int(teste.getsockname()[1])


def abrir_navegador_app(url: str) -> bool:
    candidatos = list(NAVEGADORES_APP)
    for nome in ("msedge", "chrome", "chromium", "brave"):
        encontrado = shutil.which(nome)
        if encontrado:
            candidatos.append(encontrado)
    for caminho in candidatos:
        if Path(caminho).exists():
            try:
                subprocess.Popen([caminho, f"--app={url}", "--window-size=1440,940",
                                  "--disable-features=Translate", "--no-first-run"])
                return True
            except OSError:
                continue
    return False


def abrir_janela_nativa(url: str) -> bool:
    """Janela desktop de verdade (WebView2 no Windows), sem navegador.

    A tela de abertura é a primeira página que a janela mostra (interface/splash
    dentro do próprio app), então não há risco de abrir duas janelas.
    """
    try:
        import webview  # type: ignore
    except ImportError:
        return False
    icone = config.caminho_icone()
    try:
        webview.create_window(
            f"{APP_NOME} — {APP_SLOGAN}", url,
            width=1440, height=940, min_size=(1080, 720),
            background_color=config.PALETA["fundo"],
            text_select=True,
        )
        opcoes = {"debug": False}
        if icone and config.plataforma() == "windows":
            opcoes["icon"] = icone
        try:
            webview.start(**opcoes)
        except TypeError:
            webview.start()
        return True
    except Exception as erro:  # noqa: BLE001
        print(f"Janela nativa indisponível ({erro}).")
        return False


def abrir_janela(url: str) -> None:
    if abrir_janela_nativa(url):
        return
    if abrir_navegador_app(url):
        print("Janela nativa indisponível nesta máquina: abrindo em modo aplicativo.")
        # mantém o processo vivo enquanto o servidor estiver em uso
        try:
            while True:
                time.sleep(5)
        except KeyboardInterrupt:
            return
    print("Abrindo no navegador padrão.")
    webbrowser.open(url)
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        return


def autoteste(porta: int) -> int:
    """Percorre a API, gera materiais e confere o banco — sem abrir janela."""
    print(f"{APP_NOME} {VERSAO} — autoteste")
    servidor, _ = iniciar_em_segundo_plano(porta)
    base = f"http://127.0.0.1:{porta}"
    falhas = []

    def chamar(rota: str, metodo: str = "GET", corpo: dict | None = None):
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        pedido = urllib.request.Request(base + rota, data=dados, method=metodo,
                                        headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=60) as resposta:
            return json.loads(resposta.read().decode("utf-8"))

    checagens = [
        ("painel", lambda: chamar("/api/inicio")),
        ("produtos", lambda: chamar("/api/produtos")),
        ("motores", lambda: chamar("/api/motores")),
        ("agenda", lambda: chamar("/api/agenda")),
        ("regras", lambda: chamar("/api/regras")),
        ("config", lambda: chamar("/api/config")),
        ("integrações", lambda: chamar("/api/integracoes")),
        ("catálogo do VA", lambda: chamar("/api/produtos/importar-va", "POST", {})),
        ("interface", lambda: urllib.request.urlopen(base + "/", timeout=20).status == 200),
    ]
    for nome, funcao in checagens:
        try:
            resultado = funcao()
            ok = bool(resultado) if not isinstance(resultado, bool) else resultado
            print(f"  [{'ok' if ok else 'falhou'}] {nome}")
            if not ok:
                falhas.append(nome)
        except Exception as erro:  # noqa: BLE001
            print(f"  [falhou] {nome}: {erro}")
            falhas.append(nome)

    produtos = chamar("/api/produtos")["produtos"]
    if produtos:
        for motor in ("M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09",
                      "M12", "M13", "M14", "M15", "M16", "M17", "M18", "M19", "M20",
                      "M10", "M11"):
            try:
                resposta = chamar(f"/api/motores/{motor}/executar", "POST", {"produto_id": produtos[0]["id"]})
                status = resposta.get("status")
                print(f"  [{status}] {motor}: {resposta.get('resumo')}")
                if status != "ok":
                    falhas.append(motor)
            except Exception as erro:  # noqa: BLE001
                print(f"  [falhou] {motor}: {erro}")
                falhas.append(motor)

    try:
        chamar("/api/parar", "POST", {})
        chamar("/api/retomar", "POST", {})
        print("  [ok] interrupção geral")
    except Exception as erro:  # noqa: BLE001
        print(f"  [falhou] interrupção geral: {erro}")
        falhas.append("interrupcao")

    servidor.shutdown()
    if falhas:
        print(f"\n{len(falhas)} falha(s): {', '.join(falhas)}")
        return 1
    print("\nAutoteste concluído sem falhas.")
    return 0


def autoteste_instalador(relatorio: Path) -> int:
    """Teste local do pacote, com dados sintéticos isolados e sem envio externo."""
    from marketron.core.guarda import Guarda
    from marketron.motores import obter
    import tempfile
    with tempfile.TemporaryDirectory(prefix="marketron-pacote-") as tmp:
        config.DIR_DADOS = Path(tmp) / "dados"
        config.DIR_FOTOS = config.DIR_DADOS / "fotos"
        config.BANCO = config.DIR_DADOS / "marketron.db"
        config.DIR_SAIDAS = Path(tmp) / "saidas"
        config.PECAS = []
        db.inicializar()
        db.config_definir("modo_gratuito", True)
        permitido, _ = Guarda.pode_gastar(10.0, "autoteste")
        if permitido:
            raise RuntimeError("Proteção de custos falhou")
        servidor, linha = iniciar_em_segundo_plano(0)
        try:
            base = f"http://127.0.0.1:{servidor.server_port}"
            with urllib.request.urlopen(base + "/", timeout=10) as resposta:
                if resposta.status != 200 or len(resposta.read()) < 500:
                    raise RuntimeError("Interface ausente")
            with urllib.request.urlopen(base + "/api/motores", timeout=10) as resposta:
                if resposta.status != 200 or not json.load(resposta):
                    raise RuntimeError("API dos motores indisponível")
            produto = db.um("SELECT * FROM produtos ORDER BY id LIMIT 1")
            if produto is None:
                raise RuntimeError("Catálogo sintético indisponível")
            resultado = obter("M04").rodar({"produto_id": produto["id"], "tipos": ["post"]})
            if resultado.get("status") != "ok":
                raise RuntimeError("Redator não executou")
            resultado = obter("M05").rodar({"produto_id": produto["id"]})
            if resultado.get("status") != "ok":
                raise RuntimeError("Designer não executou")
            from PIL import Image
            pecas = resultado.get("saida", {}).get("pecas", [])
            if not pecas:
                raise RuntimeError("Imagem não gerada")
            for peca in pecas:
                caminho = Path(peca["arquivo"]).resolve()
                if not caminho.is_relative_to(config.DIR_SAIDAS.resolve()):
                    raise RuntimeError("Saída fora da pasta isolada")
                with Image.open(caminho) as imagem:
                    imagem.verify()
            relatorio.write_text(json.dumps({"ok": True, "interface": True,
                "redator": True, "designer": True, "custo_bloqueado": True}), encoding="utf-8")
        finally:
            servidor.shutdown()
            servidor.server_close()
            linha.join(timeout=10)
    return 0


def principal() -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NOME} — {APP_SLOGAN}")
    parser.add_argument("--porta", type=int, default=int(os.environ.get("MARKETRON_PORTA", 8765)))
    parser.add_argument("--web", action="store_true", help="somente servidor, sem janela")
    parser.add_argument("--autoteste", action="store_true", help="verifica tudo sem abrir janela")
    parser.add_argument("--autoteste-instalador", type=Path, help="teste sintético isolado; caminho de relatório")
    argumentos = parser.parse_args()
    if argumentos.autoteste_instalador:
        return autoteste_instalador(argumentos.autoteste_instalador)

    identificar_no_windows()
    db.inicializar()
    porta = porta_livre(argumentos.porta)

    if argumentos.autoteste:
        return autoteste(porta)

    servidor, _ = iniciar_em_segundo_plano(porta)
    url = f"http://127.0.0.1:{porta}/"
    print(f"{APP_NOME} {VERSAO} — dados em {config.DIR_DADOS}")
    print(f"Servindo em {url}")

    try:
        if argumentos.web:
            while True:
                time.sleep(3600)
        else:
            # a janela nativa precisa rodar na thread principal
            abrir_janela(url)
    except KeyboardInterrupt:
        pass
    finally:
        servidor.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
