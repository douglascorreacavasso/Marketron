"""Executa o código real de cada janela em Xvfb; nenhuma composição de mockup."""
import os,sys,json,subprocess,time,traceback
from pathlib import Path
from PIL import Image,ImageGrab

ROOT=Path(sys.argv[1]).resolve()
OUT=ROOT/"evidencia";OUT.mkdir(exist_ok=True)

def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")

def tk_capture(app):
    import tkinter as tk
    import runpy
    from tkinter import ttk
    os.chdir(ROOT/app);sys.path.insert(0,str(ROOT/app))
    sys.argv=["app"]
    os.environ["LOCALAPPDATA"]=str(OUT/"sandbox-dados"/app)
    os.environ["ESPECIALISTA_DADOS"]=str(OUT/"sandbox-dados"/app)
    os.environ["FOTON_DADOS"]=str(OUT/"sandbox-dados"/app)
    events=[]
    def capture(win,name):
        win.update_idletasks();win.update();time.sleep(.2);win.update()
        x,y,w,h=win.winfo_rootx(),win.winfo_rooty(),win.winfo_width(),win.winfo_height()
        ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(OUT/(name+".png"))
        rows=[]
        def walk(parent):
            for c in parent.winfo_children():
                if isinstance(c,tk.Toplevel):continue
                if c.winfo_ismapped():
                    cx,cy=c.winfo_rootx()-x,c.winfo_rooty()-y;cw,ch=c.winfo_width(),c.winfo_height()
                    label=""
                    try:label=str(c.cget("text"))
                    except tk.TclError:pass
                    interactive=c.winfo_class() in ("TButton","Button","TCheckbutton","Checkbutton","TEntry","Entry","TCombobox","Text","Listbox","Treeview","TScale")
                    rows.append({"class":c.winfo_class(),"label":label,"rect":[cx,cy,cw,ch],"requested":[c.winfo_reqwidth(),c.winfo_reqheight()],"interactive":interactive,
                                 "clipped":bool(cx<0 or cy<0 or cx+cw>w+1 or cy+ch>h+1),
                                 "compressed":bool(interactive and c.winfo_class() in ("TButton","Button","TCheckbutton","Checkbutton") and (cw+3<c.winfo_reqwidth() or ch+3<c.winfo_reqheight()))})
                walk(c)
        walk(win)
        events.append({"screen":name,"size":[w,h],"widgets":rows})
    def mainloop(win,*args,**kwargs):
        win.geometry("+20+20");win.update()
        capture(win,app)
        geometry=win.geometry()
        w,h=win.minsize();win.geometry(f"{w}x{h}+20+20")
        capture(win,app+"-minimo")
        win.geometry(geometry);win.update()
        # Open real secondary windows without changing actual campaign data.
        def button(widget,label):
            for child in widget.winfo_children():
                try:
                    if isinstance(child,(ttk.Button,tk.Button)) and child.cget("text")==label:return child
                except tk.TclError:pass
                q=button(child,label)
                if q is not None:return q
        def dialog(label,suffix):
            b=button(win,label)
            if b is None:return
            before=set(str(c) for c in win.winfo_children() if isinstance(c,tk.Toplevel))
            b.invoke();win.update()
            for c in win.winfo_children():
                if isinstance(c,tk.Toplevel) and str(c) not in before:
                    c.geometry("+20+20");capture(c,app+"-"+suffix);c.destroy()
        sample={"pesquisador":"Analisar técnicas cadastradas","criador":"Criar propostas textuais","publicador":"Validar intenção de distribuição","analista":"Calcular indicadores observados"}.get(app)
        if sample:
            b=button(win,sample)
            if b is not None:b.invoke();capture(win,app+"-resultado")
        if app=="pesquisador":dialog("Nova missão","missao")
        if app=="analista":dialog("Laboratório A/B","ab")
        if app=="publicador":
            for child in win.winfo_children():
                def real_mode(w):
                    for c in w.winfo_children():
                        if isinstance(c,ttk.Checkbutton) and "Modo Aula" in c.cget("text") and c.instate(["selected"]):c.invoke()
                        real_mode(c)
                real_mode(child)
            dialog("Abrir fila real de distribuição","fila")
        if app=="foton":
            from tkinter import filedialog
            from PIL import ImageDraw
            fixture=OUT/"fixture-foton.png";im=Image.new("RGB",(640,420),"#16304c");d=ImageDraw.Draw(im)
            d.rectangle((90,70,550,350),fill="#286b87");d.ellipse((215,95,425,305),fill="#eab65d");im.save(fixture)
            original=filedialog.askopenfilename;filedialog.askopenfilename=lambda **kw:str(fixture)
            try:
                button(win,"Abrir imagem").invoke();capture(win,app+"-editor")
                w,h=win.minsize();win.geometry(f"{w}x{h}+20+20");capture(win,app+"-editor-minimo");win.geometry(geometry);win.update();dialog("Mesa de camadas","camadas")
            finally:filedialog.askopenfilename=original
        write(app+"-layout.json",events);win.destroy()
    tk.Tk.mainloop=mainloop
    runpy.run_module("app",run_name="__main__")

def browser_capture():
    from playwright.sync_api import sync_playwright
    import shutil
    env=dict(os.environ,MARKETRON_DADOS=str(OUT/"sandbox-dados"/"marketron"),MARKETRON_SAIDAS=str(OUT/"sandbox-saidas"))
    log=(OUT/"marketron-server.log").open("w",encoding="utf-8")
    p=subprocess.Popen([sys.executable,"run_marketron.py","--web","--porta","18765"],cwd=ROOT/"gerente",env=env,stdout=log,stderr=subprocess.STDOUT)
    try:
        import urllib.request
        for _ in range(60):
            try:
                with urllib.request.urlopen("http://127.0.0.1:18765/",timeout=1):break
            except Exception:time.sleep(.5)
        with sync_playwright() as pw:
            exe=shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
            if not exe:raise RuntimeError("Chrome ausente")
            browser=pw.chromium.launch(executable_path=exe,headless=True,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1440,"height":940},device_scale_factor=1)
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto("http://127.0.0.1:18765/");page.locator("#splash").wait_for(state="detached",timeout=30000);page.wait_for_timeout(600)
            page.screenshot(path=str(OUT/"marketron.png"))
            page.locator('[data-secao="integracoes"]').click();page.wait_for_timeout(700);page.screenshot(path=str(OUT/"marketron-integracoes.png"))
            group=page.evaluate("""() => {
              const candidates=[...document.querySelectorAll('button,input,select,h1,h2,h3')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth});
              const elements=candidates.slice(0,60).map((e,i)=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {id:'e'+(i+1),parent:null,tag:e.tagName.toLowerCase(),rect:{x:r.x,y:r.y,width:r.width,height:r.height},style:{fontSize:parseFloat(s.fontSize),radius:parseFloat(s.borderRadius)||0}}});
              return {schema:'rip-web-group/1',viewport:{width:innerWidth,height:innerHeight},elements};
            }""")
            write("marketron-dom.json",group)
            page.set_viewport_size({"width":1080,"height":720});page.wait_for_timeout(400);page.screenshot(path=str(OUT/"marketron-minimo.png"))
            write("marketron-browser.json",{"errors":errors,"horizontal_overflow":page.evaluate("document.documentElement.scrollWidth>innerWidth")})
            browser.close()
    finally:
        p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill()
        log.close()

if __name__=="__main__":
    if len(sys.argv)>2:tk_capture(sys.argv[2])
    else:
        failures=[]
        for app in ("pesquisador","criador","publicador","analista","foton"):
            r=subprocess.run([sys.executable,__file__,str(ROOT),app],capture_output=True,text=True,timeout=90)
            if r.returncode:failures.append({"app":app,"erro":r.stderr[-4000:]})
        try:browser_capture()
        except Exception:failures.append({"app":"marketron","erro":traceback.format_exc()})
        write("falhas-captura.json",failures)
        # Remove dados temporarios antes do artefato.
        import shutil
        for p in (OUT/"sandbox-dados",OUT/"sandbox-saidas"):shutil.rmtree(p,ignore_errors=True)
        if failures:raise RuntimeError(str(failures))
