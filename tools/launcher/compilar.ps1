# Compila el lanzador de Nexo Lab sin instalar nada: usa el compilador de C# que ya trae Windows (.NET Framework 4).
# Uso:  powershell -ExecutionPolicy Bypass -File compilar.ps1 [-Destino "C:\ruta\Nexo Lab.exe"]
param([string]$Destino = (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Nexo Lab.exe'))
$ErrorActionPreference = 'Stop'
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path $csc)) { throw "No se encontró csc.exe en $csc" }

# Icono sencillo (cuadrado azul con una N), generado con System.Drawing: no hace falta ningún archivo externo.
Add-Type -AssemblyName System.Drawing
$ico = Join-Path $aqui 'nexo-lab.ico'
$bmp = New-Object System.Drawing.Bitmap 64, 64
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'; $g.Clear([System.Drawing.Color]::Transparent)
$g.FillRectangle((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 59, 91, 219))), 4, 4, 56, 56)
$f = New-Object System.Drawing.Font 'Segoe UI', 32, ([System.Drawing.FontStyle]::Bold), ([System.Drawing.GraphicsUnit]::Pixel)
$sf = New-Object System.Drawing.StringFormat; $sf.Alignment = 'Center'; $sf.LineAlignment = 'Center'
$g.DrawString('N', $f, [System.Drawing.Brushes]::White, (New-Object System.Drawing.RectangleF 4, 4, 56, 56), $sf)
$g.Dispose()
$ic = [System.Drawing.Icon]::FromHandle($bmp.GetHicon())
$fs = [System.IO.File]::Create($ico); $ic.Save($fs); $fs.Close()

& $csc /nologo /target:winexe /optimize+ "/out:$Destino" "/win32icon:$ico" `
  /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Management.dll `
  (Join-Path $aqui 'NexoLabLauncher.cs')
if ($LASTEXITCODE -ne 0) { throw "La compilación falló (código $LASTEXITCODE)" }
"Compilado: $Destino ($([int]((Get-Item $Destino).Length/1KB)) KB)"
