// Nexo Lab · lanzador de escritorio.
// Arranca server.py en segundo plano (sin ventana de consola), espera a que responda y abre el panel.
// No contiene lógica del panel: solo lo inicia, lo detiene y evita el problema de un servidor viejo en el puerto.
//
// Argumentos (opcionales):
//   /simulacion    arranca en modo simulación (puerto 8772; las acciones de Control no cambian nada real)
//   /detener       detiene el servidor de Nexo Lab (en 8770 y 8772)
//   /reiniciar     fuerza el reinicio si ya está en marcha
//   /sinnavegador  no abre el navegador ni muestra mensajes al detener (útil para pruebas)
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Management;
using System.Net;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

static class NexoLabLauncher
{
    const int PuertoNormal = 8770, PuertoSimulacion = 8772;
    const string Titulo = "Nexo Lab";

    [STAThread]
    static int Main(string[] args)
    {
        bool simulacion = false, detener = false, reiniciar = false, sinNavegador = false;
        foreach (string a in args)
        {
            switch (a.ToLowerInvariant().TrimStart('-', '/'))
            {
                case "simulacion": simulacion = true; break;
                case "detener": detener = true; break;
                case "reiniciar": reiniciar = true; break;
                case "sinnavegador": sinNavegador = true; break;
            }
        }
        Application.EnableVisualStyles();

        if (detener) return Detener(sinNavegador);

        string proyecto = BuscarProyecto();
        if (proyecto == null)
        {
            Aviso("No encuentro la carpeta del proyecto (nexo-lab).\n\nDeja este programa en el Escritorio, junto a la carpeta que contiene «nexo-lab», " +
                  "o crea un archivo «nexo-lab.ruta» a su lado con la ruta completa de la carpeta.", MessageBoxIcon.Warning);
            return 2;
        }

        int puerto = simulacion ? PuertoSimulacion : PuertoNormal;
        string url = "http://127.0.0.1:" + puerto + "/index.html";
        int pid = PidEnPuerto(puerto);

        if (pid > 0)
        {
            if (!EsNexoLab(pid))
            {
                Aviso("El puerto " + puerto + " lo está usando otro programa, no Nexo Lab.\nCierra ese programa o cambia el puerto.", MessageBoxIcon.Warning);
                return 3;
            }
            // Un servidor viejo con código antiguo es la trampa clásica: si el código es más nuevo que el proceso, se reinicia.
            if (reiniciar || CodigoMasNuevoQueElProceso(proyecto, pid))
            {
                MatarYEsperar(pid, puerto);
            }
            else
            {
                if (!sinNavegador) Abrir(url);
                return 0;
            }
        }

        Process servidor = IniciarServidor(proyecto, puerto, simulacion);
        if (servidor == null)
        {
            Aviso("No pude iniciar Python.\n\nInstala Python 3 o comprueba que «python» o «py» funcionan desde una consola.", MessageBoxIcon.Error);
            return 4;
        }

        bool listo = EsperarServidor(servidor, puerto, simulacion);
        if (!listo && servidor.HasExited)
        {
            Aviso("El servidor se cerró al arrancar.\n\nPrueba a ejecutar «python server.py " + puerto + "» en la carpeta del proyecto para ver el error.", MessageBoxIcon.Error);
            return 5;
        }
        if (!sinNavegador) Abrir(url);
        return 0;
    }

    // ---------- localizar el proyecto ----------
    static string BuscarProyecto()
    {
        string exeDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        var candidatos = new List<string>();
        candidatos.Add(Path.Combine(exeDir, "nexo-lab"));
        try
        {
            string ruta = Path.Combine(exeDir, "nexo-lab.ruta");
            if (File.Exists(ruta)) candidatos.Insert(0, File.ReadAllText(ruta).Trim());
            foreach (string sub in Directory.GetDirectories(exeDir))
                candidatos.Add(Path.Combine(sub, "nexo-lab"));
            string padre = Directory.GetParent(exeDir) != null ? Directory.GetParent(exeDir).FullName : null;
            if (padre != null) candidatos.Add(Path.Combine(padre, "nexo-lab"));
        }
        catch (Exception) { /* se sigue con lo que haya */ }
        foreach (string c in candidatos)
            if (File.Exists(Path.Combine(c, "server.py")) && File.Exists(Path.Combine(c, "control.py"))) return c;
        return null;
    }

    // ---------- procesos y puertos ----------
    static int PidEnPuerto(int puerto)
    {
        try
        {
            var psi = new ProcessStartInfo("netstat", "-ano -p tcp")
            {
                UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true
            };
            using (Process p = Process.Start(psi))
            {
                string salida = p.StandardOutput.ReadToEnd();
                p.WaitForExit(5000);
                var rx = new Regex(@"^\s*TCP\s+\S+:(\d+)\s+0\.0\.0\.0:0\s+\S+\s+(\d+)\s*$", RegexOptions.Multiline | RegexOptions.IgnoreCase);
                foreach (Match m in rx.Matches(salida))
                    if (int.Parse(m.Groups[1].Value) == puerto) return int.Parse(m.Groups[2].Value);
            }
        }
        catch (Exception) { }
        return 0;
    }

    static bool EsNexoLab(int pid)
    {
        try
        {
            using (var q = new ManagementObjectSearcher("SELECT CommandLine FROM Win32_Process WHERE ProcessId=" + pid))
                foreach (ManagementObject o in q.Get())
                {
                    object cl = o["CommandLine"];
                    if (cl != null && cl.ToString().ToLowerInvariant().Contains("server.py")) return true;
                }
        }
        catch (Exception) { }
        return false;
    }

    static bool CodigoMasNuevoQueElProceso(string proyecto, int pid)
    {
        try
        {
            DateTime inicio = Process.GetProcessById(pid).StartTime;
            DateTime nuevo = DateTime.MinValue;
            foreach (string f in Directory.GetFiles(proyecto, "*.py"))
                nuevo = Max(nuevo, File.GetLastWriteTime(f));
            string ops = Path.Combine(proyecto, "ops");
            if (Directory.Exists(ops))
                foreach (string f in Directory.GetFiles(ops, "*.ps1")) nuevo = Max(nuevo, File.GetLastWriteTime(f));
            return nuevo > inicio;
        }
        catch (Exception) { return false; }   // si no se puede saber, no se reinicia
    }

    static DateTime Max(DateTime a, DateTime b) { return a > b ? a : b; }

    static void MatarYEsperar(int pid, int puerto)
    {
        try { Process.GetProcessById(pid).Kill(); } catch (Exception) { }
        for (int i = 0; i < 40 && PidEnPuerto(puerto) > 0; i++) Thread.Sleep(250);
    }

    static int Detener(bool silencioso)
    {
        int parados = 0;
        foreach (int puerto in new[] { PuertoNormal, PuertoSimulacion })
        {
            int pid = PidEnPuerto(puerto);
            if (pid > 0 && EsNexoLab(pid)) { MatarYEsperar(pid, puerto); parados++; }
        }
        if (!silencioso) Aviso(parados > 0 ? "Nexo Lab detenido." : "Nexo Lab no estaba en marcha.", MessageBoxIcon.Information);
        return 0;
    }

    // ---------- arranque ----------
    static Process IniciarServidor(string proyecto, int puerto, bool simulacion)
    {
        var intentos = new List<string[]>();
        intentos.Add(new[] { "py", "-3 server.py " + puerto });
        intentos.Add(new[] { "python", "server.py " + puerto });
        string uv = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "uv", "python");
        try
        {
            if (Directory.Exists(uv))
                foreach (string d in Directory.GetDirectories(uv))
                {
                    string exe = Path.Combine(d, "python.exe");
                    if (File.Exists(exe)) intentos.Add(new[] { exe, "server.py " + puerto });
                }
        }
        catch (Exception) { }

        foreach (string[] it in intentos)
        {
            try
            {
                var psi = new ProcessStartInfo(it[0], it[1])
                {
                    WorkingDirectory = proyecto, UseShellExecute = false, CreateNoWindow = true
                };
                if (simulacion) psi.EnvironmentVariables["NEXO_SIMULAR"] = "1";
                else psi.EnvironmentVariables.Remove("NEXO_SIMULAR");
                Process p = Process.Start(psi);
                Thread.Sleep(700);
                if (p != null && !p.HasExited) return p;   // si «py»/«python» no existían o falló al instante, se prueba el siguiente
            }
            catch (Win32Exception) { }
        }
        return null;
    }

    static bool Responde(int puerto)
    {
        try
        {
            var rq = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + puerto + "/api/estado");
            rq.Timeout = 3000; rq.ReadWriteTimeout = 3000; rq.Proxy = null;
            using (var rs = (HttpWebResponse)rq.GetResponse()) return (int)rs.StatusCode == 200;
        }
        catch (Exception) { return false; }
    }

    static bool EsperarServidor(Process servidor, int puerto, bool simulacion)
    {
        bool listo = false;
        var form = new Form
        {
            Text = Titulo, FormBorderStyle = FormBorderStyle.FixedDialog, StartPosition = FormStartPosition.CenterScreen,
            ClientSize = new Size(430, 110), MaximizeBox = false, MinimizeBox = false, TopMost = true, ShowInTaskbar = true
        };
        var etiqueta = new Label
        {
            Text = (simulacion ? "Iniciando Nexo Lab en modo simulación…" : "Iniciando Nexo Lab…") +
                   "\nLa primera lectura de VirtualBox puede tardar hasta 30 s.",
            AutoSize = false, Location = new Point(16, 14), Size = new Size(400, 44)
        };
        var barra = new ProgressBar { Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 30, Location = new Point(16, 66), Size = new Size(398, 18) };
        form.Controls.Add(etiqueta);
        form.Controls.Add(barra);

        var hilo = new Thread(() =>
        {
            DateTime limite = DateTime.Now.AddSeconds(150);
            while (DateTime.Now < limite && !servidor.HasExited)
            {
                if (Responde(puerto)) { listo = true; break; }
                Thread.Sleep(400);
            }
            try { form.Invoke((MethodInvoker)delegate { form.Close(); }); } catch (Exception) { }
        });
        hilo.IsBackground = true;
        form.Shown += delegate { hilo.Start(); };
        Application.Run(form);
        return listo;
    }

    static void Abrir(string url)
    {
        try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); } catch (Exception) { }
    }

    static void Aviso(string texto, MessageBoxIcon icono)
    {
        MessageBox.Show(texto, Titulo, MessageBoxButtons.OK, icono);
    }
}
