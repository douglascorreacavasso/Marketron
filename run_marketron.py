"""Iniciador do MARKETRON — executável Windows com janela própria e ícone.

Uso:
    python run_marketron.py                # abre a janela do programa
    python run_marketron.py --web          # só o servidor, para abrir no navegador
    python run_marketron.py --autoteste    # verifica o programa inteiro sem janela
    python run_marketron.py --porta 8790   # outra porta local
"""
from __future__ import annotations

# Janela do Windows • infraestrutura Codex, 27/12/2026
def janela_desktop(win):
    """Windows. Reutiliza o cabeçalho do aplicativo, sem título duplicado."""
    import sys
    if sys.platform != 'win32' or not hasattr(win.events, 'before_show'):
        return win

    def comando_janela_v2(action):
        import ctypes as c
        from ctypes import wintypes as w
        u = c.WinDLL('user32')
        h = w.HWND(win.native.Handle.ToInt64())
        if action in ('min', 'max', 'close'):
            cmd = {'min':0xf020,'max':0xf120 if u.IsZoomed(h) else 0xf030,'close':0xf060}
            u.PostMessageW(h, 0x112, cmd[action], 0)
        elif action == 'move':
            u.PostMessageW(h, 0xA1, 2, 0)
        elif win.resizable and not u.IsZoomed(h):
            hit = {'w':10,'e':11,'n':12,'nw':13,'ne':14,'s':15,'sw':16,'se':17}
            if action in hit:
                u.PostMessageW(h, 0xA1, hit[action], 0)

    attached = False
    def attach():
        nonlocal attached
        if attached:
            return
        from System.Drawing import Region
        from System.Drawing.Drawing2D import GraphicsPath
        from System.Windows.Forms import FormWindowState, FormBorderStyle, Screen
        form = win.native
        def resize(*args):
            if form.IsDisposed or form.WindowState == FormWindowState.Minimized:
                return
            w, h = int(form.Width), int(form.Height)
            if min(w, h) < 64:
                return
            if form.WindowState == FormWindowState.Maximized:
                form.Region = None
                return
            r = min(30, round(14 * int(getattr(form, 'DeviceDpi', 96)) / 96))
            shape = GraphicsPath()
            try:
                shape.AddArc(0, 0, 2*r, 2*r, 180, 90)
                shape.AddArc(w-2*r, 0, 2*r, 2*r, 270, 90)
                shape.AddLine(w, r, w, h)
                shape.AddLine(w, h, 0, h)
                shape.CloseFigure()
                form.Region = Region(shape)
            finally:
                shape.Dispose()
        def monitor(*args):
            if form.WindowState == FormWindowState.Normal:
                form.MaximizedBounds = Screen.FromControl(form).WorkingArea
        form.FormBorderStyle = getattr(FormBorderStyle, 'None')
        attached = True
        form.Resize += resize
        form.LocationChanged += monitor
        monitor()
        resize()

    def loaded():
        if not win.evaluate_js(r"""
(() => {
 if (document.getElementById('desktop-controls-v2')) return true;
 const api = window.pywebview?.api;
 if (!api?.comando_janela_v2) return false;
 const send = action => api.comando_janela_v2(action);
 const box = document.createElement('div');
 box.id = 'desktop-controls-v2';
 box.setAttribute('role','group');
 box.setAttribute('aria-label','Janela');
 box.style.cssText='display:flex;align-items:center;gap:4px;position:fixed;right:10px;top:8px;z-index:2147483646;color:#fff;user-select:none';
 const grip=document.createElement('span');
 grip.textContent='⠿';
 grip.title='Arrastar janela';
 grip.style.cssText='cursor:move;font:20px/28px Segoe UI Symbol,sans-serif;padding:0 4px;color:inherit';
 box.append(grip);
 for (const [act,icon,label] of [['min','−','Minimizar'],['max','□','Maximizar ou restaurar'],['close','×','Fechar']]) {
   const b=document.createElement('button');
   b.type='button'; b.title=label; b.setAttribute('aria-label',label);
   b.textContent=icon;
   b.style.cssText='all:initial;box-sizing:border-box;display:grid;place-items:center;width:30px;height:30px;cursor:pointer;font:16px/1 Segoe UI,sans-serif;color:inherit;border:1px solid #8886;border-radius:8px;background:#8882';
   b.onmouseenter=()=>b.style.background=act==='close'?'#c03232':'#8885';
   b.onmouseleave=()=>b.style.background='#8882';
   b.onfocus=()=>b.style.outline='2px solid currentColor';
   b.onblur=()=>b.style.outline='';
   b.onclick=e=>{e.stopPropagation();send(act)};
   box.append(b);
 }
 document.body.append(box);
 let head;
 function sync(){
   const next=document.querySelector('.topo') || document.querySelector('header,.topbar,.topo,.top,.titulo');
   if(next && next!==head){
     head=next;
     head.style.setProperty('padding-right','148px','important');
     head.style.setProperty('box-sizing','border-box','important');
     if(getComputedStyle(head).display==='flex') head.style.flexWrap='wrap';
   }
   const bounds=head?.getBoundingClientRect();
   box.style.top=(bounds && bounds.top>=-1 && bounds.top<32 ? Math.max(5,bounds.top+(Math.min(62,bounds.height)-30)/2):7)+'px';
   box.style.color=head?getComputedStyle(head).color:'white';
   box.style.background=(!bounds || bounds.bottom<34 || bounds.top>32)?'#202329':'transparent';
   if(box.style.background==='#202329'||box.style.background==='rgb(32, 35, 41)') box.style.color='white';
   box.style.borderRadius='8px';
   box.hidden=!!document.fullscreenElement;
   box.style.display=box.hidden?'none':'flex';
 }
 sync();
 window.addEventListener('resize',sync);
 document.addEventListener('fullscreenchange',sync);
 window.addEventListener('scroll',sync,{passive:true});
 new MutationObserver(()=>{if(!head?.isConnected)sync();if(!box.isConnected)document.body.append(box)}).observe(document.body,{childList:true,subtree:true});
 document.addEventListener('mousedown',e=>{
   if(e.button!==0 || e.target.closest('button,input,textarea,a,select,[role=button],[onclick],[contenteditable],label,canvas,svg,.chip,[data-action]'))return;
   if(e.target===grip || e.target===head || (head?.contains(e.target)&&e.target.matches('h1,h2,.brand,.marca,strong,small'))){
     e.preventDefault();send(e.detail===2?'max':'move');
   }
 });
 for(const [edge,style] of Object.entries({n:'top:0;left:6px;right:6px;height:4px',s:'bottom:0;left:6px;right:6px;height:4px',w:'left:0;top:6px;bottom:6px;width:4px',e:'right:0;top:6px;bottom:6px;width:4px',sw:'left:0;bottom:0',se:'right:0;bottom:0',nw:'left:0;top:0',ne:'right:0;top:0'})){
   const el=document.createElement('div');
   el.style.cssText='position:fixed;z-index:2147483647;cursor:'+edge+'-resize;'+style+(edge.length===2?';width:9px;height:9px':'');
   el.onmousedown=e=>{if(!e.button){e.preventDefault();send(edge)}};
   document.body.append(el);
 }
 return true;
})()

"""):
            return
        from System import Action
        win.native.Invoke(Action(attach))

    win.expose(comando_janela_v2)
    win.events.loaded += loaded
    return win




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
