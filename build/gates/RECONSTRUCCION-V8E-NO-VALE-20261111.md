# La reconstrucción del árbol v8e NO vale (11-nov-2026, 03:10)

Se intentó reconstruir `kernel/pokes/optim-ouke6/linux-7.2.9-v8e` (ausente en esta copia del repo: carpeta
ignorada por git) a partir de `~/r3-work/dest{2}/linux-7.2.9` (salida de `reproducir-arbol.sh`)
+ `0001-icc-uke-sync-nodrv` + `0002-gunyah-wdt-resume`, y **falló la prueba dura**: reproducir el `Image.gz`
de v8e bit a bit.

## Evidencia

| Intento | Árbol | `Image.gz` | `Image` |
|---|---|---|---|
| v8e real (build11) | `linux-7.2.9-v8e` | **`bde9052f…b713`** (17 624 535 B) | `88b112a1…` (52 111 872 B) |
| reconstrucción (dest2 + 0001 + 0002) | build11r | `23d811b0…` (17 626 004 B) | `e9c4467f…` |
| + ficheros de `dest` (uke-abl.c, arm-smmu-qcom.c, dts) | build11r | `e3dc636b…` (17 623 848 B) | `b6c73863…` |

`diff` de cadenas contra el `Image` real: el árbol reconstruido **no** lleva, entre otras:

- `camera ACTLR write did not stick` (parche de `camss`),
- `qcom,cliffs-camss` (compatible del DT de cámara),
- y **sí** lleva `qcom-battmgr-usb`, que v8e eliminó (overlay USB v2 / `usb-psy-name`).

Es decir: al árbol le faltan parches uke de la serie k/l posteriores a la base senemos (cámara, DT, USB v2).
`dest2` es anterior a `dest` (a `dest` le falta el arreglo de panic por DT ajeno, que sí está en v8e); aun
usando `dest` siguen faltando parches. La serie completa no está en el repo en orden aplicable.

## Consecuencia

- **No se ha construido v8f.** Un kernel hecho desde este árbol no sería «v8e + config»: sería senemos + un
  subconjunto de parches, con el overlay USB viejo (el que rompía USB) y sin los arreglos de cámara/DT.
  Empaquetarlo y llamarlo v8f sería engañoso y peligroso.
- `build/gates/build-v8f.sh` **aborta** si `build11r/arch/arm64/boot/Image.gz` != `bde9052f…`: es el gate que
  impide construir sobre un árbol no verificado.
- Nada se ha escrito en la tablet; no se ha flasheado nada.

## Qué hace falta para desbloquear

1. El árbol **exacto** `linux-7.2.9-v8e` (el que estaba en `kernel/pokes/optim-ouke6/`, ~1,9 GB, con
   `native-generated/` y los parches k/l aplicados), o
2. la serie completa de parches uke en orden aplicable (`build/gates/patches/` tiene diffs sueltos, no la
   serie), o
3. un `git bundle`/tar del árbol desde la máquina donde se compiló.

Con el árbol restaurado, la secuencia es: `build-v8f.sh` (verifica `bde9052f` y compila) →
`build-v8f-propios.sh ouke11` → `mk-modules-v8f.sh` → `repack-senemos-v8f.py` → `flash-senemos-v8f-gated.sh
--check`.
