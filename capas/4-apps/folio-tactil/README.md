# folio-tactil: el menú de Archivos (Folio) solo con clic derecho o pulsación larga (10-dic-2026)

**Síntoma (dueño, 10-dic):** en Archivos, al tocar una carpeta con el dedo se abría el menú contextual.

**Causa (código de Folio 0.8.4, `src/FolderGrid.qml:43`, `FolderList.qml:79`, `FolderColumns.qml` ×3, `Sidebar.qml` ×3):** el menú cuelga de
`TapHandler { acceptedButtons: Qt.RightButton; onTapped: … }`. En Qt `acceptedButtons` solo filtra eventos de un punto con botón (ratón,
lápiz); un toque de pantalla (`QTouchEvent`) no lleva botones y pasa el filtro, así que **cualquier toque corto** dispara el «clic
derecho». No era uke-gestures (`tap2` = 2 dedos; su journal no tiene ningún `tap2` el 10-dic) ni el lápiz.
Upstream (github.com/omacom/folio) sigue igual en `241f149` (10-dic): ningún `TouchScreen` en `src/*.qml`.

**Arreglo:** `tactil-menu.py` reescribe esos 8 `TapHandler`: el original queda para `Mouse | TouchPad | Stylus` y al lado se añade otro
solo `TouchScreen` que hace lo mismo en `onLongPressed` (umbral por defecto de Qt, ~800 ms). Toque corto = seleccionar; doble toque = abrir
(lo que ya hacía `FileTile`/`FileRow`); pulsación larga = menú. Con ratón y lápiz, sin cambios.

**Paquete:** `build.sh` (clang cruzado + sysroot de la tablet, toolchain de `../uke-notes-cross/aarch64-uke.cmake`) →
`folio-0.8.4-1.1-aarch64.pkg.tar.zst`. Mismos 193 ficheros que `folio-0.8.4-1`. Necesita un sysroot con Qt igual al del PC (6.12.1 el
10-dic: `~/builds/uke-sysroot-20261210`, que además lleva `usr/lib/glib-2.0/include`, ausente en la lista de `build.sh sysroot`).

```bash
UKE_SYSROOT=$HOME/builds/uke-sysroot-20261210 FOLIO_SRC=<clon de omacom/folio> ./build.sh
```

**Ojo:** un `folio` más nuevo del repo `[omarchy]` (0.8.5+) sustituye a este y vuelve el fallo. Entonces: cambiar `pkgver` y la etiqueta,
volver a compilar (el script es idempotente y falla si no encuentra nada que parchear). Vuelta atrás: `pacman -U /var/cache/pacman/pkg/folio-0.8.4-1-aarch64.pkg.tar.zst`.
