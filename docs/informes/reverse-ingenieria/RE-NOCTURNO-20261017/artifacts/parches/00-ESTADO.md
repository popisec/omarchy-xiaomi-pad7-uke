# 00-ESTADO — set coherente táctil + BT para el día del flash (W4, 17-oct-2026)

Base verificada: `kernel/pokes/k52-L16-tree/` (solo lectura; pruebas en
copias `/tmp/opencode/w4-fix/`). W4 supersede 12→12v2 y 13→13v3 (viejos
renombrados a `superseded-…`, fuera del glob del día D).

## Orden exacto de aplicación (desde la raíz del árbol, `patch -p1`)

| # | Fichero en `artifacts/parches/` | Toca | Requisito |
|---|---|---|---|
| 10 | `10-touch-nt36532-base.patch` | `pinctrl-cliffs.c` + `xiaomi-uke.dts` | Ninguno (aplica sobre árbol limpio). Copia byte-idéntica de `PIPELINE-PANEL-20261014/ports/0001-touch-nt36532.patch` (sha `278757bb…4141`). |
| 11 | `11-touch-dt-superres-pen-support.patch` | `xiaomi-uke.dts` (nodo `&spi4/touchscreen@0`) | Después del 10. Convierte el delta no aplicable `delta-0002…` en parche máquina: `touchscreen-size 2136/3200 → 21360/32000` + `novatek,pen-support` + nota IRQ RISING. |
| 12 | `12-touch-mt-parser-thp-v2.patch` (sha `ab00084b…7ddd`) | `novatek-nt36xxx-spi.c` | Después del 10 (independiente del 11; toca otro fichero). Supersede a `superseded-12-touch-mt-parser-thp.patch` (sha `73d0590f…0a92`): pliega el delta THP-body de `RE-TOUCH-THP-BODY.md` §6 — `NVT_THP_FRAME_LEN 0x1674` (5748), longitud dinámica `total=0x18+w3` (acepta 5176 y 5748, manda w3; otro w3 válido avisa una vez), `dump_thp` vuelca `F[0xCA..0xDA]` + w3 + gap1 (0x138A, solo si total=5748), comentarios w3=5724 predicho, postura «no decodificar dedos en kernel» (frame crudo para userspace; MT por el HAL cuando exista). Detalle en `FIXES-W4-20261017.md`. |
| 13 | `13-touch-pen-m80p-p81c-v3.patch` (sha `076c7f85…86a5`) | `novatek-nt36xxx-spi.c` | **Después del 12v2** (reasentado sobre el árbol post-12v2). Supersede a `superseded-13-touch-pen-m80p-p81c-v2.patch` (sha `97831a5a…47`): suma el **hook de probe** (H4: crea `pen_m80p`/`pen_p81c` tras `touchscreen_parse_properties` si `pen_support`, + bit `0x120` solo en P81c), resuelve el TODO del H3 en nota, actualiza comentarios 5176→5748. |
| 20 | `20-bt-wcn6750-fragment-v2.dtsi` | — (no es parche; fragmento DT suelto) | Integrar vía fdtoverlay o en `xiaomi-uke.dts` el día D. Corrige `artifacts/bt/wcn6750-bt-fragment.dtsi` (bloque 0 descomentado + citas). Comprobado con dtc contra harness con stubs. |

Comando día D (tras `cd <árbol>`):
`for n in 10 11 12 13; do patch -p1 < <dir-parches>/$n-*.patch || exit 1; done`
(los `*.patch` aceptan el glob porque solo hay uno por número: los
`superseded-…` quedan fuera del glob a propósito).

## Convención de escala ÚNICA (cierra W2-1d)

El táctil vivo reporta `21359/31999` = superres ×10.
La escala ×10 vive **SOLO en el DT** (parche 11: sizes `21360/32000`;
`touchscreen_parse_properties` hace `max=size-1` → `prop.max 21359/31999`,
verificado en `drivers/input/touchscreen.c:85-123` del árbol).
El driver usa `prop.max_x/max_y` **tal cual**: el parche 13 define
`pen_max = data->prop.max_x/max_y` SIN multiplicar. El borrador hacía
`(prop.max_x+1)*10-1`, que con el DT escalado daba `213599` (×100).
Coherencia comprobada: sizes DT 21360/32000, ABS del pen 21359/31999,
comentarios del 11/13 y del 12 (`super_resolution=10 → 21360x32000`) dicen lo mismo.

## Resultado dry-run (evidencia, `patch --dry-run -p1 --verbose` + `git apply --check`, 17-oct-2026, W4)

17/17 hunks OK en la línea declarada, 0 offsets, 0 fuzz, 0 fallos;
aplica­ción real secuencial rc=0 en copia mínima (estado final byte-idéntico
al árbol de trabajo revisado):

- 10: H1 `pinctrl-cliffs.c:1568` OK; H1 `xiaomi-uke.dts:530` OK, H2 `:553` OK.
- 11: H1 `xiaomi-uke.dts:577` OK.
- 12v2: H1 `:9`, H2 `:31`, H3 `:88`, H4 `:137`, H5 `:165`, H6 `:351`, H7 `:473`, H8 `:568`, H9 `:738` OK.
- 13v3: H1 `:166` (struct + defines + comentario pen_support), H2 `:581` (helpers pen), H3 `:679` (gancho IRQ + nota, ex-TODO), H4 `:932` (hook de probe) OK.
- BT v1 (fallo de referencia): `dtc` → `ERROR (phandle_references):
  /serial@888000/bluetooth: Reference to non-existent node or label "vreg_s3e_2p4"`.
- BT v2: `dtc -O dtb` exit 0, solo warnings del harness (stubs sin `reg`);
  el .dtb trae `regulators-3/vreg_s3e_2p4`, `vreg_bt_asd`, `bluetooth`
  (`enable-gpios=<tlmm 156>`, `max-speed=0x30d400`=3200000).

## Riesgos / qué falta compilar y probar el día D

1. **13v3 con hook de probe (W4: H3-TODO cerrado)**: el H4 crea `pen_m80p`/`pen_p81c`
    tras `touchscreen_parse_properties` si `pen_support`, + bit `0x120` solo en P81c
    (sigue el TODO exacto; `keybit[4] |= 0x100000000` = key 0x120, verificado).
    Queda pendiente **compilar el driver** (este set NO se ha compilado: el encargo
    W3/W4 lo prohíbe) y comprobar `getevent -p` → `ABS_X/Y 21359/31999` en ambos pens.
2. **Dedos sin decodificar en kernel (postura W4, RE-TOUCH-THP-BODY)**: el 12v2 solo
    valida el frame THP en log (`thp_frame=1`, `dump_thp=1` vuelca mutual/w3/gap1);
    el day-test con **`thp-decode.py`** (no `frame-scan.py`) sigue pendiente, y el MT
    por frame crudo requiere el port del HAL (vía relay/debugfs, no diseñado aún).
3. **BT `vddasd` sin verificar eléctricamente**: el fixed-regulator `vreg_bt_asd`
   0.95V/200µA es conservador; revisar contra esquema/ABL antes de hornear
   (alternativa: colgarlo de un rail existente). Además el fragmento v2 asume que los
   rails `vreg_{l7b,s3b,s1b,s2b}` existen en el DT destino con esos nombres.
4. **IRQ**: RISING confirmado (nota en el 11); no gastar un ciclo en FALLING salvo
   panel TM díscolo.
5. Si `evtest` muestra ejes permutados, intercambiar `size-x/size-y` (1 línea, 1 ciclo).
