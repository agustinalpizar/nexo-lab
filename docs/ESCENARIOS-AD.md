# Escenarios de práctica de Active Directory (lab.local)

Ejercicios guiados para practicar soporte de TI con el panel de Nexo Lab, sobre el dominio `lab.local` (Active Directory/SRV01). Requiere que SRV01 esté encendida y que la credencial `NexoLab:AD` esté configurada (ver [GUIA.md](GUIA.md), sección Active Directory).

**Reglas del laboratorio**
- Solo cambia cuentas de laboratorio dentro de `OU=Usuarios,OU=Lab,DC=lab,DC=local`. El panel ya lo impone con `ouPermitidas`.
- Nunca uses cuentas privilegiadas ni `Administrator`: el panel no las deja modificar.
- Cada cambio se confirma una a una. Anota qué hiciste y a qué hora en tu bitácora.

---

## Escenario 1: Diagnosticar una cuenta (solo lectura)

**Historia.** Un usuario dice que «no puede entrar». Tu trabajo es averiguar por qué sin cambiar nada.

1. En Control, abre **Cuentas de AD y control** y busca la cuenta `lventas`.
2. Revisa el detalle: habilitada o no, bloqueada o no, estado de la contraseña, último inicio de sesión y grupos.
3. Responde por escrito:
   - ¿La cuenta está habilitada?
   - ¿Está bloqueada? Si lo está, ¿desde cuándo?
   - ¿La contraseña expiró o debe cambiarse al iniciar sesión?
   - ¿A qué grupos pertenece?

**Lo que aprendes.** Distinguir una cuenta deshabilitada de una bloqueada, y leer el estado de la contraseña antes de tocar nada.

---

## Escenario 2: Deshabilitar y volver a habilitar

**Historia.** Una persona deja la empresa y su cuenta debe quedar inactiva hasta revisarla.

1. Busca `lventas` y confirma que está habilitada.
2. Deshabilítala desde el panel. Confirma el cambio.
3. Comprueba en el detalle que aparece como deshabilitada.
4. Intenta entender por qué el panel no te deja deshabilitar cuentas privilegiadas (busca una cuenta protegida y pásale el ratón por encima para ver el motivo).
5. Vuelve a habilitarla y confirma el cambio.

**Lo que aprendes.** Que deshabilitar es reversible y que la cuenta conserva sus grupos y su historial. Practicas el ciclo completo de una baja temporal.

---

## Escenario 3: Desbloquear una cuenta

**Historia.** Un usuario escribió mal su contraseña varias veces y quedó bloqueado.

> Esta práctica requiere que la cuenta esté bloqueada. Si no lo está, no hay nada que desbloquear: puedes simular el caso bloqueándola desde un cliente (por ejemplo CLI01) con contraseñas erróneas, pero solo con una cuenta de laboratorio.

1. Confirma en el detalle que la cuenta está **bloqueada** y que tiene fecha de bloqueo.
2. Desbloquéala desde el panel y confirma el cambio.
3. Vuelve a leer el detalle y verifica que ya no aparece bloqueada.
4. Anota la diferencia entre «bloqueada» (por intentos fallidos) y «deshabilitada» (decisión administrativa).

**Estado.** El desbloqueo está implementado, pero aún no se ha probado en el dominio real (ver GUIA.md).

---

## Escenario 4: Restablecer una contraseña

**Historia.** Un usuario olvidó su contraseña y necesita una temporal.

1. Busca la cuenta de prueba.
2. Usa **Restablecer contraseña**. El panel genera una contraseña temporal de 16 caracteres y la muestra **una sola vez**.
3. Entrégala por un canal seguro (en el laboratorio, solo a ti mismo). No la copies en el informe.
4. Confirma que la cuenta quedó marcada como «debe cambiarla al iniciar sesión».

**Lo que aprendes.** Por qué una contraseña temporal debe cambiarse en el primer inicio, y por qué nunca se registra ni se guarda.

**Estado.** El restablecimiento está implementado, pero aún no se ha probado en el dominio real (ver GUIA.md).

---

## Qué sigue

- **Escenario 5 (idea):** dos clientes (CLI01 y otro) y una cuenta bloqueada por intentos fallidos; diagnosticar desde el registro de eventos de SRV01.
- Medir el tiempo de cada caso y anotar qué pasos faltaron en la guía.
