# uke.koi — ciclo de vida (G2), lógica de `koi.js`

Todo es lógica pura (`.pragma library`, se prueba con `node test.js`). El aspecto lo pinta el shader con los datos de abajo.

## Dónde se guarda el estado (y por qué)
Leído en `WidgetHost.qml` y `Home.qml` (6-dic-2026):
- `host.cached` / `host.setCached(v)` → `Home.cache`, un objeto **en memoria** de `Home.qml`: sobrevive a que se reconstruya la página (cada edición del layout la reconstruye), pero **se pierde al reiniciar el shell**. No sirve para persistir.
- `host.saveSettings({estado: obj})` → `Home.setConfig` → `commit` → `saveTimer` → `flush()` escribe `~/.config/omamobile/` (layout con `config` por widget; `mergeUserConfig` conserva claves que el manifest no nombra). **Esto sí persiste.**

Elección: **persistencia = `saveSettings({estado: K.guardar(st)})`**; **`setCached(st)` con el `st` vivo** (posiciones incluidas) solo para sobrevivir a reconstrucciones sin teletransportar peces. Al arrancar: `cached` si existe, si no `K.cargar(host.settings.estado, Date.now(), {W,H,temp})`.
Cada guardado reconstruye la página (todas sus casillas, el koi también): **F9 (10-dic): nunca con el estanque a la vista** (`K.tocaGuardar`), solo tras 8 s oculto o cada ≥3 min oculto; con la casilla a la vista ese rehacer era el pantallazo negro. Guardar con poco ritmo. `st.sucio` es un contador que sube cuando cambia algo persistente (comida, puesta, eclosión, muerte); recomendado: si cambió, guardar como mucho cada 2–5 min, al ocultarse (`shown=false`) y tras un evento mayor (`st.muertes`, `nextId` o `generaciones` cambian). Nota: el manifest no debe declarar `estado` en `defaults` con otro tipo.

## Uso desde `Widget.qml`
1. `st = K.cargar(obj|null, Date.now(), {W, H, temp})` (o `K.crear`); `K.redimensionar` si cambia el lienzo.
2. `K.mostrar(st, shown)` cuando cambia `host.shown` (al mostrar se marca el día como visto y arranca la espera de 2 s para un hundimiento pendiente). Al volver a mostrarse tras un rato: `K.ponerAlDia(st, Date.now())`.
3. En cada fotograma: `K.step(st, dt, Date.now())` (con `ahora` real; sin él integra `dt`). `K.tocar(st,x,y)` como antes. `st.temp = °C` y `st.noche` los pone el widget.
4. `K.uniformes(st, wTarde, wNoche)` → mapa nombre → `[x,y,z,w]`.
Modo de pruebas: `opts.acelerado = N` (1 día = N s). Otros `opts`: `semilla`, `ahora`, `temp`, `edades:[a,b]`, `vacio`, `demo` (sin ciclo), `quieto`.

## API
`crear · cargar · guardar · redimensionar · step · tocar · uniformes · momento · mostrar · ponerAlDia · alimentarHoy · etapa(pez,ahora) · escala(pez,ahora) · edadDias · album(st) · piedras(st) · poblacion(st) · variedadDe(genes) · factorTemp(°C)`.
`ponerAlDia` devuelve los días resueltos (0 con el reloj atrasado). `alimentarHoy` marca «se dio de comer hoy» sin granos (pruebas).

### Por pez (`st.peces[]` = joven en adelante; `st.alevines[]` = alevines, objetos ligeros)
`id, nombre, nombreIdx, nacimiento (ms), genes{base,mancha1,mancha2,patron,semilla}, variedad, comidas, vidaPrevista (días), muertePendiente, gen`; movimiento: `x,y,ang,curva,fase,vel`; aspecto: `etapa` (alevin|joven|adulto|viejo), `k` (escala continua; largo real = `ETAPAS[etapa].L*k`), y del hundimiento `z` (0→1), `tumbado` (0→1), `ojoCerrado` (0/1), `apagado` (0, 1/3, 2/3, 1), `muriendo`.
Uniformes por pez `f0..f5` (`a,b,c,d` como en G1, con `d` empaquetando los genes directos: `base+8·m1+64·m2`, `patron+8·cod`, `semilla%97`, `tumbado`) y **nuevo `fNe = [apagado, ojoCerrado, edadDías, muriendo]`**. Un pez con `apagado≥1` se manda a ceros.
Alevines `al0..al7`: `[x,y,ang, base*8+fase]` (color = gen `base`).

### Por estanque
`st.huevos {dx,dy,n,seed}` (vista del nido; `u.egg`), `st.nidada[]` (huevos), `st.lotos[] {x,y,brote 0..1}` (últimos 4 recuerdos; `u.lo0..lo3 = [x,y,brote,tono]`, brote −1 = vacío), `st.brillos[]` (destello de eclosión 1,2 s; `u.bri0..1`), `st.cortejo {a,b,cx,cy,t}` (activo 8 s), `st.hundiendo {id,t,x,y}` (`u.hun = [x,y,t,0]`, t = −1 si no hay; el shader saca anillo 5,0–8,6 s, burbujas 2,2/5,4/6,8/8,2 s y onda a partir de `t`), `st.ondas[]` con `dur` (la onda final dura 3 s y `u.onN` ya escala el radio con `dur`), `st.recuerdos[]`, `st.generaciones` (camino de piedras), `st.temp/tf` (factor de velocidad suavizado), `st.muertes`, `st.sucio`.
`album(st)`: una fila por koi (muertos recientes + vivos): `nombre, variedad, genes, nacimiento, muerte|null, gen, raro (karasu/tancho), vivo`.

## Reglas y números
- **Etapas** (días, efectivos): huevo 0–1, alevín 1–4, joven 4–10, adulto 10–42, viejo ≥42; **vida prevista** 50–70 d por pez (uniforme, determinista por id). Largo continuo por interpolación suavizada entre (1d,3,5 px) (4d,5,5) (10d,14) (42d,22) (60d,25).
- **Calendario real**; edad efectiva = edad + min(15 % de la edad, 0,02 d por grano comido) → comer acelera ≤15 %. Nunca muere por descuido.
- **Puesta**: ≥2 adultos libres, población (peces+huevos) <6, se comió ese día, ≥4 días desde la anterior, no en invierno de calendario (21-dic→20-mar) ni con `temp ≤ 2 °C`. Probabilidad 0,8 (con 4 o menos), 0,2 (con 5), 0 (con 6); 1–3 huevos (sin pasar de 6). En vivo, la primera comida del día decide y lanza el **cortejo** (2 adultos en círculo de 12 px, 8 s; persecución pura 0,6 rad por delante, 0,9× velocidad); al acabar salen los huevos junto al nenúfar grande. **Eclosión** al cerrarse el día de la puesta **y, desde F9 (10-dic), un huevo por día** (el huevo k, al cerrarse el día de la puesta + k). La cría recién salida espera en `st.entrada` (cuenta para la población, el álbum y los nombres; `guardar` la marca con `p[12] = 1`) y entra en el agua **de una en una y a la vista**: la primera 1,5 s después de mostrarse, las demás cada 6 s, junto al nido y con su brillo (`pasoEntrada`), aunque se hayan acumulado tras días sin mirar. En los días sin mirar, los adultos que aún esperan también cuentan para la puesta (no para el cortejo en vivo). Días sin abrir el widget: se presume que se dio de comer el 30 % de ellos.
- **Herencia**: cada gen de un progenitor al azar, 10 % de mutación por gen; una mutación es «grande» (karasu/tancho) el 15 % de las veces; karasu/tancho sin padre que lo sea y sin mutación grande se anulan (≈6 % de raros medido). Variedad = coincidencia exacta con la tabla; si no, la común más parecida.
- **PRNG**: el azar de un día depende solo de (semilla, día, uso) → puesta al día idéntica a simular día a día (probado). El movimiento usa `st.seed` aparte.
- **Muerte**: solo por vejez, como mucho una por día (la más pasada de vida), siempre queda otro pez; si es el último, llega un huevo visitante y morirá cuando haya otro. Con el widget a la vista (o al volver, ≤7 d) queda `muertePendiente` (pez quieto) y a los 2 s de verse se reproduce el hundimiento: 0–3 quieto, 3–5 se tumba (ojo cerrado a 4,4), 5–10 `z` 0→1 girando 17°, 10–11,2 `apagado` en 3 escalones, 12,2 sale de la lista + onda final + recuerdo, 12,6–14,2 brota el loto, 10–17 el koi más cercano se acerca. Ausencia >7 días: se resuelve en silencio (el loto cae en un punto determinista).
- **Estanque vacío** → huevo visitante (eclosiona a las 24 h). **Puesta al día**: tope 120 días; reloj atrasado = 0 días y el reloj interno no retrocede.
- **Movimiento**: alevines en banco (radio 6) tras un adulto; jóvenes ansia 1,9, reacción 0,05–0,3 s y van a la última onda; adultos ansia 1,5, reacción 0,5–1,4 s, rumbos >45 px; viejos 3,5 px/s con pausas bajo el nenúfar grande y sin competir por comida. Velocidad × `factorTemp` (≤2 °C 0,3; 4–9 °C 0,6; 11–19 °C 1; 21–27 °C 1,2; ≥29 °C 1; rampas entre medias). Separación: cabezas ≥6 px (empuje ≤20 px/s).
- **JSON** (`guardar`): arrays compactos, nacimientos en minutos, posiciones de recuerdos en ‰; ≤16 recuerdos. Peor caso medido 1364 B (límite 2048); 200 días simulados ≤508 B.
