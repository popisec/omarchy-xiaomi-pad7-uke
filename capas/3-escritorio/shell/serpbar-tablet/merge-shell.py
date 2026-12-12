#!/usr/bin/python3 -I
"""merge-shell.py TABLETA.json PORTATIL.json SALIDA.json — shell.json de la tablet con la barra del portatil.

- `bar` entero del portatil (barra usuario.serpbar, layout, apariencia), tal cual.
- Los widgets que solo tiene la tablet se anaden al layout en su misma seccion: asi siguen activados (en Omarchy un
  bar-widget esta activo si esta en el layout). serpbar no usa ese layout para dibujar; los dibuja desde sus ajustes.
- Equivalencias: omarchy.network -> uke.network (copia con QR; las dos a la vez se pelearian por el IPC
  omarchy.network) y omarchy.elsewhen -> uke.elsewhen (no hay elsewhen first-party en el 4.0.6), con sus ajustes.
- `plugins` (ajustes de omafind) del portatil con las carpetas a indexar cambiadas a las de la tablet.
- `dock` del portatil (inerte en la tablet: no hay dock first-party en el 4.0.6).
- `idle` y lo demas, de la tablet (el reposo lo gestiona la sesion de bateria)."""
import json, sys

tab = json.load(open(sys.argv[1], encoding="utf-8"))
lap = json.load(open(sys.argv[2], encoding="utf-8"))
out = json.loads(json.dumps(tab))

RENAME = {"omarchy.network": "uke.network", "omarchy.elsewhen": "uke.elsewhen", "backmeupplz.navidrome": "uke.navidrome"}
# Quitados por el duenio (22-oct ~22:00); el QR y la bateria exacta pasaron a los paneles de serpbar.
REMOVE = {"crmne.hyprmoncfg", "omarchy.weather", "backmeupplz.navidrome", "uke.network", "uke.bateria",
          "p0werj0int.powerbar", "uke.apps",
          # 22-oct ~22:40: omafind fuera y el reloj mundial sin pildora (el plugin se queda instalado, desactivado)
          "radimsem.omafind", "uke.elsewhen",
          # 27-oct: el plugin no esta instalado en la tablet (el portatil si lo tiene)
          "marcho78.yapper"}
TABLET_DIRS = ["Documents", "Downloads", "Music", "Notas", "Pictures", "Videos"]

bar = json.loads(json.dumps(lap["bar"]))
lay = bar["layout"]
for sec, items in lay.items():
    if isinstance(items, list):
        for it in items:
            if isinstance(it, dict) and it.get("id") in RENAME:
                it["id"] = RENAME[it["id"]]
# uke.elsewhen: idioma fijado al generar; °C y 24 h como en el portatil (es_ES)
for it in lay.get("centerEnd", []):
    if it.get("id") == "uke.elsewhen":
        it.update({"units": "C", "hour24": True})

for sec in list(lay):
    if isinstance(lay[sec], list):
        lay[sec] = [it for it in lay[sec] if not (isinstance(it, dict) and it.get("id") in REMOVE)]
# El 4.0.6 solo cuenta left/center/right para dar un widget por activado (PluginRegistry.findEntryLocation); el
# portatil (Omarchy dev) tiene elsewhen en centerEnd. Se pasa a center para que se cargue (serpbar no usa este layout).
for sec in ("centerBegin", "centerEnd"):
    moved = [it for it in lay.get(sec, []) if isinstance(it, dict) and it.get("id") == "uke.elsewhen"]
    if moved:
        lay[sec] = [it for it in lay[sec] if it not in moved]
        lay.setdefault("center", []).extend(moved)
have = {it.get("id") for items in lay.values() if isinstance(items, list) for it in items if isinstance(it, dict)}
added = []
for sec, items in tab["bar"].get("layout", {}).items():
    if not isinstance(items, list):
        continue
    for it in items:
        if isinstance(it, dict) and it.get("id") and it["id"] not in have and it["id"] not in REMOVE:
            keep = {k: v for k, v in it.items() if not k.startswith("powerbar")}
            lay.setdefault(sec if sec in lay else "right", []).append(keep)
            have.add(it["id"]); added.append(it["id"])
out["bar"] = bar

plugins = [p for p in json.loads(json.dumps(lap.get("plugins", []))) if p.get("id") not in REMOVE]
for p in plugins:
    if p.get("id") == "radimsem.omafind":
        vol = (p.get("roots") or [{}])[0].get("volume", "")
        p["roots"] = [{"path": "/home/omarchy/" + d, "volume": vol, "excludes": []} for d in TABLET_DIRS]
        p["setupDone"] = False          # el motor y el modelo se preparan en la tablet
# El servicio del teclado en pantalla (omarkyy.tablet) solo se carga si su id esta en bar.layout o en plugins[]
# (PluginRegistry.qml de 4.0.6). Se anade tambien a plugins[] para que no dependa del layout.
if not any(p.get("id") == "omarkyy.tablet" for p in plugins):
    plugins.append({"id": "omarkyy.tablet"})
out["plugins"] = plugins
# El fondo de Omarchy queda tapado al 100 % por el motor de fondos de serpantinum (capa wallpaper-bg) y solo gasta memoria de GPU
# (BARRA-PORTATIL-TABLET §14.1). El puente de serpbar vigila ~/.local/state/omarchy/current/background, no este plugin.
QUITAR_FONDO_OMARCHY = True
# Notificaciones: el servidor es serpbar (auditoria 26-oct §3.6, parches/01): Quickshell solo admite uno y el de Omarchy
# ganaba, dejando mudo y vacio el centro de notificaciones de serpbar.
dis = [d for d in out.get("disabledPlugins", []) if QUITAR_FONDO_OMARCHY or d != "omarchy.background"]
for d in (["omarchy.background"] if QUITAR_FONDO_OMARCHY else []) + ["omarchy.notifications"]:
    if d not in dis: dis.append(d)   # sin reordenar lo que ya hay: el diff con la tablet da 0
out["disabledPlugins"] = dis
if "dock" in lap:
    out["dock"] = lap["dock"]

json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("bar del portatil:", bar.get("id"), "| anadidos de la tablet:", ", ".join(added) or "-")
