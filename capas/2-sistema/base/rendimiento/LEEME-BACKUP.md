# uke-perf-20261110 — copia y reversión del tuning de rendimiento

Sesión `rendimiento-20261110` (10-nov-2026). Aquí está **todo lo que se tocó** y cómo volver atrás.
Informe completo: `docs/informes/rendimiento/RENDIMIENTO-20261110.md` del repo `omarchy-uke`.

## Qué hay en esta carpeta

| Ruta | Qué es |
|---|---|
| `etc-sysctl.d/98-uke-vm.conf` | copia **anterior** (sin `min_free_kbytes`) |
| `etc-sysctl.d/99-uke-zram.conf` | copia **anterior** (con `vm.swappiness=100`) |
| `etc-sysctl.d/99-omarchy-sysctl.conf` | copia (sin cambios) |
| `etc-systemd/uke-zram.service{,.d}` | copia (sin cambios) |
| `etc-systemd/earlyoom` | copia (sin cambios) |
| `hypr/*.lua` | copia de `monitors`, `looknfeel`, `tablet`, `hyprland` (sin cambios) |
| `estado/sysctl-antes.txt` | `sysctl -a` completo antes de tocar nada |
| `estado/config-kernel-ouke10.txt` | `/proc/config.gz` del kernel en marcha |
| `estado/free-antes.txt`, `estado/gpu-antes.txt` | memoria y GPU antes |

## Reversión, comando a comando

### 1. `vm.swappiness` volver a 100

```bash
sysctl -w vm.swappiness=100
sed -i 's/^vm.swappiness=60/vm.swappiness=100/' /etc/sysctl.d/99-uke-zram.conf
```

### 2. `vm.min_free_kbytes` volver a 45056

```bash
sysctl -w vm.min_free_kbytes=45056
sed -i '/^vm.min_free_kbytes=/d' /etc/sysctl.d/98-uke-vm.conf
```

O, para dejarlo todo como estaba de golpe:

```bash
cp etc-sysctl.d/98-uke-vm.conf /etc/sysctl.d/
cp etc-sysctl.d/99-uke-zram.conf /etc/sysctl.d/
sysctl --system
```

### 3. Sonda de juego

```bash
systemctl disable --now uke-juego-sonda
rm /etc/systemd/system/uke-juego-sonda.service /usr/local/bin/uke-juego-sonda
systemctl daemon-reload
rm -rf /var/log/uke-perf
```

### 4. Modo juego

```bash
uke-juego off          # devuelve lo guardado en /run/uke-juego.estado
rm /usr/local/bin/uke-juego
```

Si se perdió el estado (por ejemplo tras reiniciar el compositor) y algo quedó cambiado:

```bash
echo simple_ondemand > /sys/class/devfreq/3d00000.qcom,kgsl-3d0/governor   # en caso de haberlo tocado
echo 255000000       > /sys/class/devfreq/3d00000.qcom,kgsl-3d0/min_freq
echo 50              > /sys/class/devfreq/3d00000.qcom,kgsl-3d0/polling_interval
echo 100000000       > /sys/class/devfreq/1d84000.ufshc/min_freq
renice -n 0 -p $(pgrep -x steamwebhelper) $(pgrep -x quickshell)
hyprctl eval 'hl.config({render={direct_scanout=0}})'
```

Nada de esto toca particiones ni el arranque: **el par (boot_a/dtbo_a) no se ha modificado**.

## Trampa apuntada para el futuro

En Hyprland 0.56 con el parser **Lua**, `hyprctl keyword` **no funciona**:

```
keyword can't work with non-legacy parsers. Use eval.
```

Los cambios en caliente van por `hyprctl eval 'hl.config({...})'`.
