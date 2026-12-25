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

# Isolated desktop shell module, bundled inline so other archive bytes stay unchanged.
import types as _shell_types
_shell_module=_shell_types.ModuleType("shell_window")
exec(compile('"""Generic Windows desktop chrome for pywebview. No application operations."""\nimport ctypes\nimport os\nfrom pathlib import Path\nimport threading\n\nWINDOW_JS=r"""\n(()=>{if(document.querySelector(\'#desktop-shell-controls\'))return true;\nconst h=document.querySelector(\'.topo,#topo,header,.topbar,.app-header\')||document.body;\nconst c=document.createElement(\'span\');c.id=\'desktop-shell-controls\';c.role=\'group\';c.setAttribute(\'aria-label\',\'Controles da janela\');\nconst s=document.createElement(\'style\');s.textContent=\'#desktop-shell-controls{display:inline-flex;align-items:center;gap:4px;margin-left:auto;flex-shrink:0;z-index:9999;color:inherit;float:right}#desktop-shell-controls button{width:36px;height:30px;border:1px solid currentColor;border-radius:8px;background:transparent;color:inherit;font:16px system-ui;cursor:pointer;padding:0}#desktop-shell-controls button:hover{background:rgba(128,160,190,.22)}#desktop-shell-controls button:last-child:hover{background:#a93752;color:white}#desktop-shell-controls button:focus-visible{outline:2px solid #87baf8}.desktop-shell-drag{min-width:36px;min-height:28px;cursor:grab;display:inline-block}.desktop-shell-fallback{position:fixed;top:12px;right:12px}\';\ndocument.head.append(s);if(h===document.body)c.className=\'desktop-shell-fallback\';const d=document.createElement(\'span\');d.className=\'desktop-shell-drag\';d.title=\'Arrastar janela\';d.onpointerdown=e=>{if(e.button===0)window.pywebview.api.shell_action(\'drag\')};d.ondblclick=()=>window.pywebview.api.shell_action(\'max\');c.append(d);\nfor(const [x,label,glyph] of [[\'min\',\'Minimizar\',\'−\'],[\'max\',\'Maximizar ou restaurar\',\'□\'],[\'close\',\'Fechar\',\'×\']]){const b=document.createElement(\'button\');b.type=\'button\';b.dataset.action=x;b.setAttribute(\'aria-label\',label);b.title=label;b.textContent=glyph;b.onclick=()=>window.pywebview.api.shell_action(x);c.append(b)}\nh.append(c);document.addEventListener(\'keydown\',e=>{if(e.altKey&&e.code===\'Space\'){e.preventDefault();c.querySelector(\'button\').focus()}});return true})()\n"""\n\ndef options():\n    return dict(frameless=True,easy_drag=False,shadow=False) if os.name=="nt" else {}\n\nclass Shell:\n    def __init__(self,window):\n        self.window=window; self.ready=threading.Event();self.error=None;self.native=None\n        self._resize_start=None\n        self._prepare_lock=threading.Lock()\n        if os.name!="nt": return\n        window.expose(self.shell_action)\n        window.events.shown += self._shown\n        window.events.loaded += self._loaded\n\n    def _ui(self,fn):\n        from System import Action\n        n=self.window.native\n        if n.InvokeRequired:n.Invoke(Action(fn))\n        else:fn()\n\n    def _shown(self,*_):\n        with self._prepare_lock:\n            if self.ready.is_set():return\n            try:\n                self.native=self.window.native\n                self._ui(self._setup)\n            except Exception as e:\n                self.error=repr(e)\n                try:\n                    from System.Windows.Forms import FormBorderStyle\n                    self._ui(lambda: setattr(self.window.native,"FormBorderStyle",FormBorderStyle.Sizable))\n                except Exception:pass\n            finally:self.ready.set()\n\n    def _setup(self):\n        from System.Windows.Forms import FormWindowState,Padding,Screen,MouseButtons,Cursors\n        from System.Drawing import Region,Rectangle\n        n=self.native\n        n.MaximizedBounds=Screen.FromHandle(n.Handle).WorkingArea\n        n.KeyPreview=True\n        # Use a 7 px client border, not a Windows title bar.\n        def shape(*_):\n            prev=n.Region\n            if n.WindowState==FormWindowState.Maximized:\n                n.Padding=Padding(0);n.Region=None\n            elif n.WindowState==FormWindowState.Normal:\n                n.Padding=Padding(7)\n                gdi=ctypes.windll.gdi32\n                gdi.CreateRoundRectRgn.restype=ctypes.c_void_p\n                gdi.DeleteObject.argtypes=[ctypes.c_void_p]\n                hrgn=gdi.CreateRoundRectRgn(0,0,n.Width+1,n.Height+1,18,18)\n                if hrgn:\n                    from System import IntPtr,Int64\n                    n.Region=Region.FromHrgn(IntPtr(Int64(ctypes.c_ssize_t(hrgn).value)));gdi.DeleteObject(hrgn)\n            if prev is not None and prev != n.Region:prev.Dispose()\n        self.shape=shape\n        def edge(x,y):\n            return (-1 if x<7 else 1 if x>=n.ClientSize.Width-7 else 0,-1 if y<7 else 1 if y>=n.ClientSize.Height-7 else 0)\n        self.edge=edge\n        def calculate(bounds,dx,dy,ex,ey):\n            # Preserve the opposite edges, honor minimum size.\n            l,t,w,h=bounds\n            nw=max(n.MinimumSize.Width,w+ex*dx) if ex else w\n            nh=max(n.MinimumSize.Height,h+ey*dy) if ey else h\n            return(l+w-nw if ex<0 else l,t+h-nh if ey<0 else t,nw,nh)\n        self.resize_bounds=calculate\n        def down(_,e):\n            if e.Button!=MouseButtons.Left or n.WindowState!=FormWindowState.Normal:return\n            ex,ey=edge(e.X,e.Y)\n            if ex or ey:\n                q=n.MousePosition;b=n.Bounds;self._resize_start=(q.X,q.Y,(b.X,b.Y,b.Width,b.Height),ex,ey);n.Capture=True\n        def move(_,e):\n            if self._resize_start:\n                x,y,b,ex,ey=self._resize_start;q=n.MousePosition\n                n.Bounds=Rectangle(*calculate(b,q.X-x,q.Y-y,ex,ey))\n            else:\n                ex,ey=edge(e.X,e.Y)\n                n.Cursor=Cursors.SizeNWSE if ex*ey>0 else Cursors.SizeNESW if ex*ey<0 else Cursors.SizeWE if ex else Cursors.SizeNS if ey else Cursors.Default\n        def up(*_):self._resize_start=None;n.Capture=False\n        n.Resize+=shape;n.MouseDown+=down;n.MouseMove+=move;n.MouseUp+=up;n.MouseCaptureChanged+=lambda *_: setattr(self,"_resize_start",None) if not n.Capture else None\n        self._events=(shape,down,move,up)\n        shape()\n\n    def _loaded(self,*_):\n        if os.name=="nt":\n            if not self.ready.is_set():self._shown()\n            if self.error:raise RuntimeError(self.error)\n            self.window.evaluate_js(WINDOW_JS)\n\n    def shell_action(self,action):\n        if action not in ("min","max","close","drag"):return False\n        if not self.ready.wait(5) or self.error:return False\n        if action=="close":self.window.destroy();return True\n        if action=="min":self.window.minimize();return True\n        if action=="max":\n            from System.Windows.Forms import FormWindowState,Screen\n            def toggle():\n                n=self.native\n                if n.WindowState==FormWindowState.Maximized:n.WindowState=FormWindowState.Normal\n                else:n.MaximizedBounds=Screen.FromHandle(n.Handle).WorkingArea;n.WindowState=FormWindowState.Maximized\n            self._ui(toggle);return True\n        if action=="drag":\n            # Let Windows move the frameless form; no arbitrary input/coordinates.\n            def drag():\n                u=ctypes.windll.user32\n                u.SendMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]\n                u.ReleaseCapture();u.SendMessageW(self.native.Handle.ToInt64(),0xA1,2,0)\n            self._ui(drag);return True\n\ndef attach(window):\n    return Shell(window)\n',"<shell_window>","exec"),_shell_module.__dict__)
sys.modules["shell_window"]=_shell_module
if __name__=="__main__" and os.environ.get("MARKETRON_WINDOW_QA"):
    _qa_module=_shell_types.ModuleType("qa_shell")
    exec(compile('import json,os,time,sys\nfrom pathlib import Path\nimport webview\nfrom shell_window import options,attach\ndef run(output):\n out=Path(output)\n html=\'<!doctype html><html><head><meta charset="utf-8"></head><body style="background:#152237;color:white"><header class="topo" style="display:flex"><h1>Fixture sintética</h1></header><button id="original">Controle original</button></body></html>\'\n win=webview.create_window("QA da janela",html=html,width=850,height=650,min_size=(600,450),background_color="#152237",**options())\n shell=attach(win)\n def qa():\n  try:\n   for i in range(100):\n    if getattr(win,"native",None) is not None:break\n    time.sleep(.1)\n   if not shell.ready.is_set() and getattr(win,"native",None) is not None:shell._shown()\n   if not shell.ready.wait(12):raise RuntimeError("shown timeout")\n   if shell.error:raise RuntimeError(shell.error)\n   win.events.loaded.wait(12)\n   for i in range(50):\n    if win.evaluate_js("Boolean(document.querySelector(\'#desktop-shell-controls\'))"):break\n    time.sleep(.1)\n   result={}\n   result[\'dom\']=win.evaluate_js("document.querySelectorAll(\'#desktop-shell-controls button\').length===3&&!!document.querySelector(\'#original\')")\n   result[\'aria\']=win.evaluate_js("[...document.querySelectorAll(\'#desktop-shell-controls button\')].every(x=>x.getAttribute(\'aria-label\'))")\n   result[\'dragBinding\']=win.evaluate_js("typeof document.querySelector(\'.desktop-shell-drag\').onpointerdown===\'function\'")\n   def geometry():\n    n=shell.native\n    import ctypes\n    from System.Windows.Forms import Screen\n    result[\'frameless\']=(ctypes.windll.user32.GetWindowLongW(ctypes.c_void_p(n.Handle.ToInt64()),-16)&0x00C00000)==0\n    result[\'round\']=n.Region is not None and not n.Region.IsVisible(0,0) and n.Region.IsVisible(n.Width//2,n.Height//2)\n    result[\'resizeEdges\']=shell.edge(1,1)==(-1,-1) and shell.edge(n.ClientSize.Width-1,n.ClientSize.Height-1)==(1,1)\n    result[\'resizeBounds\']=shell.resize_bounds((100,100,850,650),-100,-100,-1,-1)==(0,0,950,750)\n   shell._ui(geometry)\n   win.evaluate_js("document.querySelector(\'[data-action=max]\').click()");time.sleep(.4)\n   def maxcheck():\n    from System.Windows.Forms import FormWindowState,Screen\n    n=shell.native;result[\'max\']=n.WindowState==FormWindowState.Maximized and n.Region is None\n    result[\'workarea\']=Screen.FromHandle(n.Handle).WorkingArea.Contains(n.Bounds)\n   shell._ui(maxcheck)\n   win.evaluate_js("document.querySelector(\'[data-action=max]\').click()");time.sleep(.4)\n   def restorecheck():\n    from System.Windows.Forms import FormWindowState\n    n=shell.native;result[\'restore\']=n.WindowState==FormWindowState.Normal and n.Region is not None\n   shell._ui(restorecheck)\n   win.evaluate_js("document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\' \',code:\'Space\',altKey:true,bubbles:true}));")\n   result[\'keyboard\']=win.evaluate_js("document.activeElement.dataset.action===\'min\'")\n   win.evaluate_js("document.querySelector(\'[data-action=min]\').click()");time.sleep(.4)\n   def mincheck():\n    from System.Windows.Forms import FormWindowState\n    result[\'min\']=shell.native.WindowState==FormWindowState.Minimized\n   shell._ui(mincheck);win.restore();time.sleep(.2)\n   # Native window only; no desktop rails or app data.\n   def screenshot():\n    from System.Drawing import Bitmap,Graphics\n    b=Bitmap(shell.native.Width,shell.native.Height);g=Graphics.FromImage(b);dc=g.GetHdc()\n    try:\n     import ctypes\n     ctypes.windll.user32.PrintWindow(ctypes.c_void_p(shell.native.Handle.ToInt64()),ctypes.c_void_p(dc.ToInt64()),2)\n    finally:g.ReleaseHdc(dc);g.Dispose()\n    b.Save(str(out)+\'.png\');b.Dispose()\n   shell._ui(screenshot)\n   out.write_text(json.dumps(result),encoding=\'utf-8\')\n   win.evaluate_js("document.querySelector(\'[data-action=close]\').click()")\n  except Exception as e:\n   import traceback\n   out.write_text(traceback.format_exc(),encoding=\'utf-8\');win.destroy()\n webview.start(qa,gui=\'edgechromium\',private_mode=True)\n\nif __name__=="__main__":run(sys.argv[1])\n',"<qa_shell>","exec"),_qa_module.__dict__)
    _qa_module.run(os.environ["MARKETRON_WINDOW_QA"])
    raise SystemExit(0)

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
        from shell_window import options as shell_options,attach as attach_shell
        window=webview.create_window(
            f"{APP_NOME} — {APP_SLOGAN}", url,
            width=1440, height=940, min_size=(1080, 720),
            background_color=config.PALETA["fundo"],
            text_select=True,**shell_options(),
        )
        desktop_shell=attach_shell(window)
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
