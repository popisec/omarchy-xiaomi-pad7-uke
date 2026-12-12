# Tailscale en la tablet (20-oct-2026)

Motivo: el router (RED-EJEMPLO-1) tiene **aislamiento de clientes WiFi**: PC y tablet en el mismo AP (02:00:5e:00:00:xx,
5500 MHz) no se ven (ARP INCOMPLETE desde el PC; ping de la tablet al PC sin respuesta; ambos llegan al router).
- `tailscale 1.104.1-1` (ALARM extra, solo depende de glibc) por `pacman -U` con .sig; `systemctl enable --now tailscaled`.
- El kernel **no tenía** netfilter (ni iptables ni nftables) → `tailscaled` moría en `router.Up`. Arreglo temporal: `/etc/default/tailscaled`
  con `FLAGS="--tun=userspace-networking"` (sin tun ni cortafuegos; las conexiones entrantes llegan a sshd igual).
  **Resuelto de raíz el 22-oct-2026 con el kernel v7** (ver más abajo): ya no hace falta el modo userspace.
- `tailscale up --hostname=uke --accept-dns=false`; el dueño aprobó el dispositivo en su cuenta.
- Nodo: **uke = 100.64.0.3**. Huella ED25519 del host comprobada igual que por USB (SHA256:<huella>).
Acceso: `ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke` (o `root@100.64.0.3`). USB (192.168.42.129) sigue valiendo.
Ojo: en modo userspace la tablet no tenía interfaz tailscale0; **con el v7 (22-oct) ya tiene `tailscale0` y sale a la tailnet nativa**.

## 21-oct-2026 — prueba de modo TUN: FALLÓ (revertida)
Probado por USB con reversión automática: `tailscale set --netfilter-mode=off`, `FLAGS=""` en `/etc/default/tailscaled`, reinicio. Resultado: no se crea `tailscale0`; `tailscaled` entra en bucle de reinicios (`linuxfw: clear iptables: could not get iptables version`, `router: failed to look up link "tailscale0"`). Revertido a `--tun=userspace-networking` y `--netfilter-mode=on` (estado verificado: `active`, nodos visibles, SSH por Tailscale y USB). Consecuencia: las apps de la tablet no alcanzan IPs 100.x (Navidrome/Jellyfin/Kavita en PC-PORTATIL, Nextcloud en SERVIDOR-01:9454). Alternativa sin probar: `--socks5-server=localhost:1055` (o `--outbound-http-proxy-listen`) + reenvíos locales o proxy por app. Detalle en `docs/informes/apps-escritorio/APPS-TABLET-20261021.md`.

## 22-oct-2026 — proxy de salida a la tailnet: HECHO (autorizado por el dueño)
`/etc/default/tailscaled` (copia previa en la tablet: `/root/tailscaled.default.bak-20261022`):
```
FLAGS="--tun=userspace-networking --outbound-http-proxy-listen=localhost:1055 --socks5-server=localhost:1055"
```
Un mismo puerto sirve **HTTP (CONNECT) y SOCKS5** (tailscaled los multiplexa); escucha solo en `127.0.0.1:1055`.
Aplicado por USB con reversión automática y turno; tras `systemctl restart tailscaled` vuelve el SSH por Tailscale.
Medido desde la tablet (22-oct, ~03 h): `https://tailnet-ejemplo.ts.net:9454/status.php` → 200 (0,17 s por HTTP, 0,12 s por
SOCKS); `http://PC-PORTATIL:4533/` → 302 (Navidrome); también vale `tailnet-ejemplo.ts.net` y la IP 100.64.0.120 (MagicDNS lo
resuelve el propio proxy aunque la tablet tenga `--accept-dns=false`). Internet sin proxy sigue igual (archlinux.org 200).
`PC-PORTATIL:8096` y `:5000` dieron 502 porque no existen. Según la sesión resto-apps, Jellyfin está en `https://tailnet-ejemplo.ts.net:9444` y Kavita en `:9455` (tras Authelia).

### Cómo usarlo en una app
- **Por variables** (curl, Python urllib/requests, Go, la mayoría de CLIs y Qt con `QNetworkProxyFactory::setUseSystemConfiguration`):
  ```
  export http_proxy=http://127.0.0.1:1055 https_proxy=http://127.0.0.1:1055
  export HTTP_PROXY=$http_proxy HTTPS_PROXY=$https_proxy
  export ALL_PROXY=socks5h://127.0.0.1:1055          # para lo que solo entiende SOCKS (usar socks5h: DNS en el proxy)
  export NO_PROXY=localhost,127.0.0.1,::1,192.0.2.0/16,.local   no_proxy=$NO_PROXY
  ```
  Ojo: el proxy **también saca a internet** (tailscaled hace de salida normal para lo que no es tailnet), así que no rompe nada
  ponerlo global, pero es más lento y conviene `NO_PROXY` para lo local. Formato de `NO_PROXY` con CIDR: curl ≥ 7.86 y Python
  lo entienden; algunas apps no.
- **Por app**: `curl -x http://127.0.0.1:1055 …`, `chromium --proxy-server=socks5://127.0.0.1:1055`, Nextcloud desktop →
  Ajustes → Red → proxy HTTP 127.0.0.1:1055. En una unidad systemd: `Environment=https_proxy=http://127.0.0.1:1055`.
- **Para toda la sesión gráfica** del usuario `omarchy`: `~/.config/environment.d/50-tailnet-proxy.conf` con las mismas
  líneas (sin `export`); aplica a lo que se lance tras volver a entrar. No está puesto: cada sesión decide por app.
- Revertir: `cp /root/tailscaled.default.bak-20261022 /etc/default/tailscaled && systemctl restart tailscaled` (con USB abierto).

## 22-oct-2026 23:40 — MODO TUN: HECHO (kernel v7 con NF_TABLES)

**Por qué ahora sí:** el kernel v6 (`…-ouke5` sin `CONFIG_NF_TABLES`) no tenía nftables ⇒ `iptables --version` daba
`Failed to initialize nft: Protocol not supported` ⇒ `tailscaled` no podía ni obtener la versión de iptables ⇒ sin TUN.
Con el **kernel v7** (`CONFIG_NF_TABLES=m` + `NFT_CT/NAT/MASQ/COMPAT=m` + `NF_NAT=m`) y sus módulos instalados
(`--post-modules`: 1154 `.ko`, `depmod -a` completo), `nft add table inet uke_prueba` → OK y `iptables-nft -S` → OK
(medido 22-oct 23:43).

**Estado aplicado en la tablet** (`/etc/default/tailscaled`):
```
PORT="41641"
FLAGS="--outbound-http-proxy-listen=localhost:1055 --socks5-server=localhost:1055"
```
(es decir: **fuera `--tun=userspace-networking`**, TUN es el modo por defecto; el proxy en 127.0.0.1:1055 se conserva)
más `tailscale set --netfilter-mode=on --accept-dns=true`.

**Medido 22-oct 23:43-23:45:**
- `tailscale0` = `100.64.0.3/32` + `fd7a:115c:a1e0::1/128`; `tailscale status` ve toda la tailnet.
- DNS: `getent hosts tailnet-ejemplo.ts.net` → `100.64.0.120`; `tailnet-ejemplo.ts.net` → `100.64.0.25`.
- Desde la tablet: `https://tailnet-ejemplo.ts.net:8088/api/config` → 200 (el vault), `:4533` → 302,
  `https://tailnet-ejemplo.ts.net:9444/` → 302 (Jellyfin), `:9445` → 302 (Navidrome), `:9454/status.php` → 200
  (Nextcloud), `:9455/` → 200 (Kavita), `http://tailnet-ejemplo.ts.net:2283/` → 200 (Immich), `archlinux.org` → 200.

### Trampas (las dos costaron un ciclo)

1. **NO reescribir `/etc/default/tailscaled` entero**: el `ExecStart` usa `--port=${PORT}`; si el fichero pierde
   `PORT="41641"`, `tailscaled` muere con `invalid value "" for flag -port` (y el `systemctl restart` falla en bucle).
   Cambiar **solo la línea FLAGS** con `sed`.
2. **El `post()` del script de flash para `sddm`** (`systemctl stop sddm`, para las pruebas de GPU) y **no lo vuelve a
   levantar**: la tablet queda sin escritorio (sin Hyprland, sin `/run/user/1001`). Después de un flash:
   `systemctl restart uke-desktop.service` y esperar ~25 s.

### Persistencia de nftables
`nf_tables` es **módulo** en el v7 ⇒ si no se carga, el próximo reinicio pierde nftables y Tailscale vuelve a caer.
Fichero nuevo: `/etc/modules-load.d/uke-nf-tables.conf` (`nf_tables`, `nft_compat`, `nft_nat`, `nft_masq`), en el repo en
`capas/2-sistema/base/optimizacion/root/etc/modules-load.d/` (lo aplica `capas/2-sistema/base/optimizacion/deploy.sh apply`).
**Solo en el v7**: en el v6 `nf_tables.ko` no existe y `modprobe nf_tables` falla.

### Para qué sirve ahora (lo que estaba bloqueado)
- `rbw` (Bitwarden CLI) **sígnora las variables de proxy** (medido 22-oct: con `HTTPS_PROXY` apuntando a un puerto
  muerto el error sigue siendo «tcp connect error: Connection timed out» hacia el vault, no «connection refused»).
  Con TUN ya no lo necesita: `rbw login` va directo al vault.
- Las apps de la tablet alcanzan la tailnet **sin** `uke-tailnet` ni reenvíos SOCKS por servicio.
