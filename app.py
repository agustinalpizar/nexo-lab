"""Nexo Lab como aplicación de escritorio.

Arranca el servidor local dentro del mismo proceso y abre el panel en una ventana propia de la aplicación
(pywebview sobre el componente WebView2 de Windows: no abre ningún navegador). Si no se puede, usa Edge o Chrome
en modo «app» como respaldo. Al cerrar la ventana, la aplicación se cierra y el servidor se detiene.

No cambia nada del panel: es el mismo server.py. Sirve igual desde el código (`python app.py`) que empaquetada
con PyInstaller (carpeta con NexoLab.exe).

Opciones:
  --simulacion   modo simulación (puerto 8772): las acciones de Control no cambian nada real
  --puerto N     usa otro puerto
  --sin-ventana  solo arranca el servidor (para pruebas); se detiene con Ctrl+C o cerrando el proceso
"""
import gc
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request

FROZEN = getattr(sys, "frozen", False)
RAIZ = os.path.dirname(os.path.abspath(sys.executable)) if FROZEN else os.path.dirname(os.path.abspath(__file__))
os.chdir(RAIZ)
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

TITULO = "Nexo Lab"


def _preparar_salida():
    """Empaquetada sin consola no hay stdout/stderr: el servidor escribe en ellos, así que se redirigen a un registro."""
    if sys.stdout is None or sys.stderr is None:
        os.makedirs(os.path.join(RAIZ, "data"), exist_ok=True)
        log = open(os.path.join(RAIZ, "data", "nexo-app.log"), "w", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log


def responde(puerto, espera=3):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/estado", timeout=espera) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def ocupado(puerto):
    """¿Hay algo escuchando? No depende de VirtualBox: un servidor lento sigue contando como abierto."""
    try:
        with socket.create_connection(("127.0.0.1", puerto), timeout=1):
            return True
    except OSError:
        return False


def _argumentos():
    a = sys.argv[1:]
    opc = {"simulacion": "--simulacion" in a, "sin_ventana": "--sin-ventana" in a, "puerto": None}
    if "--puerto" in a:
        try:
            opc["puerto"] = int(a[a.index("--puerto") + 1])
        except (ValueError, IndexError):
            pass
    return opc


def _arrancar_servidor(puerto, simulacion):
    """Importa server.py tal cual y lo deja sirviendo en hilos (el mismo código que `python server.py`)."""
    sys.argv = ["server.py", str(puerto)]
    if simulacion:
        os.environ["NEXO_SIMULAR"] = "1"
    else:
        os.environ.pop("NEXO_SIMULAR", None)
    import server  # noqa: PLC0415 - se importa aquí para que lea el puerto y el modo ya fijados
    srv = server.make_server()
    threading.Thread(target=server.recorder_loop, daemon=True).start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _esperar(puerto, limite=150):
    """Espera a que responda /api/estado (la primera lectura de VirtualBox puede tardar unos 30 s), con una ventana de progreso."""
    listo = {"ok": False}

    def sondear():
        t0 = time.time()
        while time.time() - t0 < limite:
            if responde(puerto):
                listo["ok"] = True
                return
            time.sleep(0.5)

    hilo = threading.Thread(target=sondear, daemon=True)
    hilo.start()
    # Tcl solo admite que sus objetos se liberen en el hilo que los creó. Si los recoge el recolector de basura
    # desde un hilo del servidor, Tcl cierra el programa entero (tcl86t.dll, 0x80000003). Por eso el recolector se
    # pausa mientras existe la ventana y la limpieza se hace aquí mismo, en este hilo.
    gc.disable()
    try:
        _ventana_de_progreso(hilo, listo)
    except Exception:  # noqa: BLE001 - sin tkinter se espera sin ventana
        hilo.join(limite)
    finally:
        gc.collect()
        gc.enable()
    return listo["ok"]


def _ventana_de_progreso(hilo, listo):
    """Ventanita «Iniciando…». Al volver de esta función ya nada apunta a sus objetos de Tk."""
    import tkinter as tk
    from tkinter import ttk
    raiz = tk.Tk()
    raiz.title(TITULO)
    raiz.resizable(False, False)
    raiz.attributes("-topmost", True)
    ttk.Label(raiz, text="Iniciando Nexo Lab…\nLa primera lectura de VirtualBox puede tardar hasta 30 s.",
              padding=(18, 16, 18, 8)).pack()
    barra = ttk.Progressbar(raiz, mode="indeterminate", length=380)
    barra.pack(padx=18, pady=(0, 18))
    barra.start(14)
    raiz.update_idletasks()
    w, h = raiz.winfo_reqwidth(), raiz.winfo_reqheight()
    raiz.geometry(f"+{(raiz.winfo_screenwidth() - w) // 2}+{(raiz.winfo_screenheight() - h) // 3}")

    def revisar():
        if listo["ok"] or not hilo.is_alive():
            raiz.destroy()
        else:
            raiz.after(250, revisar)
    raiz.after(250, revisar)
    raiz.mainloop()

CARGANDO = """<!doctype html><html lang="es"><meta charset="utf-8"><title>Nexo Lab</title>
<body style="margin:0;height:100vh;display:grid;place-content:center;justify-items:center;gap:14px;
background:#111c23;color:#e7eff3;font:15px 'Segoe UI',sans-serif;text-align:center">
<style>@keyframes ir{from{transform:translateX(-100%)}to{transform:translateX(350%)}}
@media (prefers-reduced-motion:reduce){i{animation:none!important}}</style>
<h1 style="margin:0;font:600 28px Bahnschrift,'Segoe UI',sans-serif">Nexo Lab</h1>
<p id="m" style="margin:0;color:#a6bac5">Leyendo VirtualBox. La primera vez puede tardar hasta 30 s.</p>
<div style="width:320px;height:4px;background:#273a46;border-radius:2px;overflow:hidden">
<i style="display:block;width:30%;height:100%;background:#6cb6ff;animation:ir 1.4s linear infinite"></i></div>"""


def _ventana_propia(url, puerto, limite=150):
    """Ventana de la propia aplicación. Devuelve False si no se pudo abrir, para usar el respaldo."""
    try:
        import webview
        webview.settings["ALLOW_DOWNLOADS"] = True      # «Exportar» y «Descargar .md»
        ventana = webview.create_window(TITULO, html=CARGANDO, width=1440, height=920, min_size=(900, 600),
                                        background_color="#111c23", text_select=True, zoomable=True, maximized=True)
        mostrada = threading.Event()
        ventana.events.shown += mostrada.set

        def cargar():
            fin = time.time() + limite
            while time.time() < fin and not responde(puerto):
                time.sleep(0.5)
            ventana.load_url(url)

        almacen = os.path.join(RAIZ, "data", "ventana")
        os.makedirs(almacen, exist_ok=True)
        webview.start(cargar, gui="edgechromium", private_mode=False, storage_path=almacen)
        return mostrada.is_set()
    except Exception as e:  # noqa: BLE001 - sin pywebview o sin WebView2 se usa Edge o Chrome
        print(f"No se pudo abrir la ventana propia ({e}); se usa el navegador como respaldo.")
        return False


def _navegador():
    pf = [os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""), os.environ.get("LocalAppData", "")]
    rutas = [os.path.join(b, *r) for r in (("Microsoft", "Edge", "Application", "msedge.exe"),
                                            ("Google", "Chrome", "Application", "chrome.exe")) for b in pf if b]
    return next((r for r in rutas if os.path.isfile(r)), None)


def _abrir_ventana(url):
    """Ventana propia (modo app) con un perfil aparte, para que el proceso viva mientras la ventana esté abierta."""
    exe = _navegador()
    if not exe:
        return None
    perfil = os.path.join(RAIZ, "data", "perfil-ventana")
    os.makedirs(perfil, exist_ok=True)
    return subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={perfil}", "--no-first-run",
                             "--no-default-browser-check", "--disable-background-mode", "--window-size=1440,920"])


def _ventana_de_respaldo(url):
    """Sin Edge ni Chrome: se abre el navegador predeterminado y una ventanita para detener la aplicación."""
    import webbrowser
    webbrowser.open(url)
    try:
        import tkinter as tk
        from tkinter import ttk
        raiz = tk.Tk()
        raiz.title(TITULO)
        ttk.Label(raiz, text=f"Nexo Lab está en marcha en {url}\nCierra esta ventana para detenerlo.", padding=18).pack()
        raiz.mainloop()
    except Exception:  # noqa: BLE001
        while True:
            time.sleep(3600)


def main():
    _preparar_salida()
    opc = _argumentos()
    puerto = opc["puerto"] or (8772 if opc["simulacion"] else 8770)
    url = f"http://127.0.0.1:{puerto}/index.html"

    if ocupado(puerto):
        print(f"Ya hay un servidor de Nexo Lab en el puerto {puerto}: se abre su panel sin arrancar otro.")
    else:
        _arrancar_servidor(puerto, opc["simulacion"])

    if opc["sin_ventana"]:
        print("Servidor en marcha; Ctrl+C para detener.")
        while True:
            time.sleep(3600)

    if _ventana_propia(url, puerto):
        return 0
    if not responde(puerto) and not _esperar(puerto):
        print("El servidor no respondió a tiempo; se abre igualmente.")
    proc = _abrir_ventana(url)
    if proc is None:
        _ventana_de_respaldo(url)
    else:
        proc.wait()
    return 0


if __name__ == "__main__":
    sys.exit(main())
