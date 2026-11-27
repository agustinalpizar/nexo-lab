# Ejecutar DENTRO de SRV01, en PowerShell como administrador.
# Crea la cuenta delegada que usa Nexo Lab y le da permisos solo sobre una OU de usuarios.
# La contrasena la escribes tu cuando se pide: no se guarda ni se muestra.
$ErrorActionPreference = 'Stop'
Import-Module ActiveDirectory

$cuenta = 'nexo-helpdesk'
$dominio = Get-ADDomain
if ($dominio.DNSRoot -ne 'lab.local') { throw "Dominio inesperado: $($dominio.DNSRoot). No se cambia nada." }

# La OU se busca dentro de OU=Lab; si no es unica, el script se detiene.
$ou = @(Get-ADOrganizationalUnit -Filter "Name -eq 'Usuarios'" -SearchBase "OU=Lab,$($dominio.DistinguishedName)")
if ($ou.Count -ne 1) { throw "Se esperaba una sola OU 'Usuarios' bajo OU=Lab y hay $($ou.Count). No se cambia nada." }
$dn = $ou[0].DistinguishedName

if (-not (Get-ADUser -Filter "SamAccountName -eq '$cuenta'")) {
    # Se crea desactivada en el contenedor Users, fuera de la OU delegada, y solo como usuario del dominio.
    New-ADUser -Name $cuenta -SamAccountName $cuenta -UserPrincipalName "$cuenta@lab.local" `
        -Path $dominio.UsersContainer -Enabled $false
}

# Una cuenta desactivada es una que aun no tiene contrasena valida: se pide hasta que el dominio la acepte.
if ((Get-ADUser $cuenta).Enabled) {
    Write-Host "La cuenta $cuenta ya esta activa: no se cambia su contrasena."
} else {
    $minimo = (Get-ADDefaultDomainPasswordPolicy).MinPasswordLength
    Write-Host "Minimo $minimo caracteres. Usa mayusculas, minusculas, numeros y un simbolo. No se vera al escribir."
    while ($true) {
        $clave = Read-Host "Contrasena nueva para $cuenta" -AsSecureString
        try {
            Set-ADAccountPassword $cuenta -Reset -NewPassword $clave
            break
        } catch [Microsoft.ActiveDirectory.Management.ADPasswordComplexityException] {
            Write-Host "El dominio la rechazo. Prueba con una mas larga y distinta. (Ctrl+C para salir)"
        }
    }
    Set-ADUser $cuenta -PasswordNeverExpires $true -Enabled $true
    Write-Host "Cuenta $cuenta activa."
}

$quien = "$($dominio.NetBIOSName)\$cuenta"
$permisos = 'CA;Reset Password;user', 'RPWP;lockoutTime;user', 'RPWP;userAccountControl;user', 'RPWP;pwdLastSet;user'
foreach ($p in $permisos) {
    dsacls $dn /I:S /G "${quien}:$p" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "dsacls fallo al dar el permiso '$p'." }
}

Write-Host ""
Write-Host "Listo. Permisos delegados solo sobre: $dn"
Write-Host "Usuario para cmdkey en la portatil: $quien"
