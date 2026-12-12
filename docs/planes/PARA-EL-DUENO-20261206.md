# Lo que tiene que hacer o probar el dueño (6-dic-2026)

Lo que ninguna sesión puede hacer por ti. Marca `[x]` al hacerlo o dile a la sesión «Pruebas y coordinación uke» qué ha salido.

## Hacer (5 min)
- [x] **Token de Claude en la tablet** (hecho 13:14; `claude auth status` con el token → `loggedIn: true`, comprobado 18:55) (sin él no funciona la reparación automática del actualizador): en la tablet, como `USUARIO-uke`,
      `~/.config/Claude/claude-code/2.1.334/35f12a8209b1/claude setup-token`, y guarda el token en `~/.config/uke/claude-token` (permisos 600).
- [x] **PC-PORTATIL** (comprobado 10-dic: `docker.service.d/10-esperar-tailscale.conf`, After=tailscale-online.target; navidrome y soulsync Up 3 días) (para que Navidrome y SoulSync sobrevivan a un reinicio): el comando de `capas/5-servidores/PC-PORTATIL/README.md` (pide tu sudo).

- [x] **Quitar el modo ensayo del actualizador** (hecho por la sesión del actualizador) (se dejó puesto para que un toque de noche no instalara nada): en la tablet
      `sudo rm /etc/uke/actualizador-simular`. Hasta entonces el widget del obrerito solo simula.

## Probar con el dedo
- [x] Selector de fondos (arrastrar, animación, sensibilidad 0.2.8) — dijiste que va bien.
- [x] ~~Navidrome: lanzadera~~ — el dueño quitó el widget (10-dic), ya no aplica.
- [x] Ajustes rápidos: bajar, subir despacio, avisos de la derecha, selector de rendimiento. — 11-dic: el dueño lo probó todo, «bien».
- [x] Koi: tocar el agua (comida y onda), tocar un pez; que se vea fluido. — 11-dic: el dueño lo probó todo, «bien».
- [x] Widget del actualizador en la barra (tocarlo arranca la comprobación). — 11-dic: el dueño lo probó todo, «bien».
- [x] Grayjay con el dedo, pantalla completa y giro. — 11-dic: el dueño lo probó todo, «bien».

## Oír
- [x] Altavoces (la salida volvió a `uke-speakers`), Navidrome y Grayjay. — 11-dic: el dueño lo probó todo, «bien».

## Con la tablet en la mano (lista larga de `PRUEBAS-20261205.md`)
- [x] Lápiz real (punta = dedo, botones; Hex con el botón pequeño tras reiniciar). — 11-dic: el dueño lo probó todo, «bien».
- [x] Desenchufar el cargador (modo carga, batería, táctil sin cargador). — 11-dic: el dueño lo probó todo, «bien».
- [x] Girar la tablet, funda, botón de encendido. — 11-dic: el dueño lo probó todo, «bien».
- [x] Dejarla quieta 3–5 min: atenúa → apaga → suspende (el «mantener despierta» se quitó). — 11-dic: el dueño lo probó todo, «bien».
- [x] Un reinicio de día: llega sola al escritorio (greetd) y todo lo de hoy sigue. — 11-dic: el dueño lo probó todo, «bien».
