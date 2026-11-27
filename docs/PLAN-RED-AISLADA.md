# Plan: red aislada de práctica (atacante + objetivo)

Fecha: 2026-11-27. Estado: **aplicado y probado el 2026-11-27**. Desde Kali: una sola interfaz además de `lo` (10.10.20.101), ping a SecSrv01 3/3, `8.8.8.8` «Network is unreachable» y `ip route` sin puerta de enlace (solo 10.10.20.0/24), así que no hay ruta IPv4 a la red de casa.

## Para qué
Practicar y poder demostrar experiencia práctica: una VM atacante y una objetivo en una red sin salida a internet ni a la red de casa. Nexo Lab debe mostrarlas como «Solo red interna lab-net».

No es objetivo de esta etapa: Proxmox, pfSense, Wazuh ni descargar máquinas vulnerables.

## Opciones consideradas
| Opción | A favor | En contra | Decisión |
|---|---|---|---|
| A. Kali 2026.3 + SecSrv01 | Ya existen; SecSrv01 es el primer blanco previsto y después se puede sumar Wazuh | SecSrv01 está endurecido: se practica reconocimiento y detección más que explotación | Recomendada |
| B. Kali + Metasploitable 2 | Se parece más al video; hay fallos para explotar | Requiere descargar una VM vulnerable | Después |
| C. Proxmox | Igual al video | La PC de escritorio no daba video (nota del 24/10) | Descartada por ahora |

La VM `Kali` anterior no se usa en esta etapa: está en estado `aborted-saved`.

## Diseño
| VM | Red | IP (DHCP de VirtualBox) |
|---|---|---|
| `kali-linux-2026.3-virtualbox-amd64` | solo adaptador 1, red interna `lab-net` | rango 10.10.20.100-150 |
| `SecSrv01` | solo adaptador 1, red interna `lab-net` | rango 10.10.20.100-150 |

- Sin adaptadores NAT, puente ni solo anfitrión.
- Portapapeles compartido, arrastrar y soltar y carpetas compartidas: desactivados en las dos.
- Servidor DHCP de VirtualBox para `lab-net`, sin puerta de enlace útil.
- La red `labnet` del Active Directory es otra y no se toca.

## Pasos
1. Apagar SRV01 desde el panel para liberar memoria (Kali 2 GB + SecSrv01 4 GB).
2. SecSrv01 tiene estado guardado: encenderla y apagarla de forma normal.
3. Tomar un snapshot `antes-lab-net` de cada VM.
4. Crear el DHCP de `lab-net` y cambiar adaptadores y opciones de compartir, con las VM apagadas.
5. Agregar `kali-linux-2026.3-virtualbox-amd64` a `control.json` y ponerla en el grupo «Práctica» junto con SecSrv01 en `servicios.json`.
6. Encender las dos y hacer las pruebas.

## Pruebas (dentro de Kali; el inicio de sesión lo hace el usuario)
| Prueba | Resultado esperado |
|---|---|
| `ip a` | Una sola interfaz además de `lo`, con IP 10.10.20.x |
| `ping -c 3 IP_DE_SECSRV01` | Responde |
| `ping -c 3 8.8.8.8` | Sin respuesta o «red inaccesible» |
| `ping -c 3 IP_DEL_ROUTER_DE_CASA` | Sin respuesta o «red inaccesible» |

Si SecSrv01 no recibe IP, revisar su configuración de red (netplan) desde su consola.

El ping a SecSrv01 puede depender de su firewall: si no responde, comprobar con `ip neigh` y `nmap -Pn -p 2222`.

## Primer ejercicio (lo hace el usuario, con guía)
Reconocimiento con Nmap desde Kali, anotar puertos y versiones, y compararlo con el firewall de SecSrv01.

## Efectos
- SecSrv01 pierde internet (sin actualizaciones) y el acceso desde la portátil por 192.168.56.20 mientras esté en `lab-net`.
- Wazuh deja de recibir sus eventos hasta que se sume a la misma red.

## Lo aplicado
- Snapshot `antes-lab-net` en las dos VM. DHCP de `lab-net` creado.
- Las dos con solo el adaptador 1 en `lab-net`, sin portapapeles ni arrastrar y soltar.
- SecSrv01 bajó de 4096 a 2048 MB para que quepan las dos.
- Direcciones del primer arranque: SecSrv01 `10.10.20.100`, Kali `10.10.20.101` (DHCP; pueden cambiar).
- SRV01 quedó con estado guardado, no apagada: no respondió a dos señales de apagado.

**Desviación del paso 2:** SecSrv01 no arrancaba desde su estado guardado porque usaba el adaptador solo anfitrión «VirtualBox Host-Only Ethernet Adapter», que ya no existe en Windows. Se tomó el snapshot (conserva la referencia a ese estado), se copió el archivo a `D:\VirtualBox VMs\_respaldo-SecSrv01-estado-2026-11-27.sav`, se descartó el estado y se arrancó desde cero.

## Vuelta atrás
Con la VM apagada:

| VM | Cómo volver |
|---|---|
| Kali 2026.3 | adaptador 1: NAT. Portapapeles y arrastrar y soltar: bidireccional |
| SecSrv01 | memoria 4096, adaptador 1: NAT. El adaptador 2 (solo anfitrión) solo funciona si antes se recrea el adaptador en VirtualBox. Portapapeles y arrastrar y soltar: desactivados |

Restaurar el snapshot revierte también el disco. El de SecSrv01 incluye el estado guardado con el adaptador que falta, así que no arrancará desde él sin recrearlo.

## Riesgo
Las dos VM están en discos que conviene vigilar: SecSrv01 en D:, que registró errores de controladora el 27/11, y Kali también en D:.
