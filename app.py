"""Nexo Lab como aplicación de escritorio.

Arranca el servidor local dentro del mismo proceso, espera a que responda y abre el panel en su propia
ventana (Edge o Chrome en modo «app»: sin pestañas ni barra de direcciones). Al cerrar la ventana, la
aplicación se cierra y el servidor se detiene.

No cambia nada del panel: es el mismo server.py. Sirve igual desde el código (`python app.py`) que empaquetada
con PyInstaller (carpeta con NexoLab.exe).

Opciones:
  --simulacion   modo simulación (puerto 8772): las acciones de Control no cambian nada real
  --puerto N     usa otro puerto
  --sin-ventana  solo arranca el servidor (para pruebas); se detiene con Ctrl+C o cerrando el proceso
"""
import os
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
    try:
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
    except Exception:  # noqa: BLE001 - sin tkinter se espera sin ventana
        hilo.join(limite)
    return listo["ok"]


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

    if responde(puerto):
        print(f"Ya hay un servidor de Nexo Lab en el puerto {puerto}: se abre su panel sin arrancar otro.")
    else:
        _arrancar_servidor(puerto, opc["simulacion"])
        if not _esperar(puerto):
            print("El servidor no respondió a tiempo; se abre igualmente.")

    if opc["sin_ventana"]:
        print("Servidor en marcha; Ctrl+C para detener.")
        while True:
            time.sleep(3600)

    proc = _abrir_ventana(url)
    if proc is None:
        _ventana_de_respaldo(url)
    else:
        proc.wait()
    return 0


if __name__ == "__main__":
    sys.exit(main())
