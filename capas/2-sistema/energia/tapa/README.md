# uke-tapa — cerrar la funda = suspender (hall → gpio-keys)
Overlay `dts/uke-tapa.dtso` (nodo `/soc/uke-hall`, gpio-keys sobre TLMM 99=SW_LID y 100=SW_TABLET_MODE, activo-bajo, wakeup-source),
cargado en caliente por `uke_tapa.ko` (cargador genérico de `../../red/bt/module/uke-ovl.h`). Informe: `docs/informes/bateria-energia/TAPA-HALL-20261018.md`.
- `./build.sh [--live-dtb F]` compila dtbo + ko y pasa el gate fdtoverlay (base y vivo).
- `./deploy.sh` plan | `--check` | `--install` (ko, drop-in logind, servicio; sin cargar) | `--load` | `--arm` (enable) | `--revert`.
- Reversa inmediata: `ssh … rmmod uke_tapa`. Interruptor de arranque: `touch /etc/uke/no-tapa`.
- Input llamado `uke-hall` (NO "Lid Switch": el Omarchy liga ese nombre a omarchy-system-lid-close, que bloquea).
- Variante horneada (futuro flash, SIN flashear): el mismo fragmento como nodo hijo de `/soc` en el dtbo; `tlmm` phandle 0x16b.
- 26-oct-2026: `debounce-interval` de lid-hall pasa de 30 a 400 ms (la funda rebota). Módulo para v8c: `out-ouke8/`
  (`OUT=…/out-ouke8 KB=…/optim-ouke6/build9 KT=…/optim-ouke6/linux-7.2.9 ./build.sh --live-dtb F`; `OUTD=out-ouke8 KREL=…-ouke8 ./deploy.sh`).
  **`rmmod` no retira el overlay si no es el último aplicado** («not topmost»: van después los de BT, audio y cámaras). Un cambio
  en el DT solo entra al reiniciar.
