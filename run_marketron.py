"""Iniciador do MARKETRON — executável Windows com janela própria e ícone.

Uso:
    python run_marketron.py                # abre a janela do programa
    python run_marketron.py --web          # só o servidor, para abrir no navegador
    python run_marketron.py --autoteste    # verifica o programa inteiro sem janela
    python run_marketron.py --porta 8790   # outra porta local
"""
from __future__ import annotations

# Janela do Windows • infraestrutura Codex, 27/12/2026
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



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
        janela_desktop(webview.create_window(
            f"{APP_NOME} — {APP_SLOGAN}", url,
            width=1440, height=940, min_size=(1080, 720),
            background_color=config.PALETA["fundo"],
            text_select=True,
        ))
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


def principal() -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NOME} — {APP_SLOGAN}")
    parser.add_argument("--porta", type=int, default=int(os.environ.get("MARKETRON_PORTA", 8765)))
    parser.add_argument("--web", action="store_true", help="somente servidor, sem janela")
    parser.add_argument("--autoteste", action="store_true", help="verifica tudo sem abrir janela")
    argumentos = parser.parse_args()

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
