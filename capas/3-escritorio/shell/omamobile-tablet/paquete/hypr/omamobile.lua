-- omamobile-tablet, fase 2: reglas de ventana de Omamobile adaptadas a la Xiaomi Pad.
-- Lo instala `omamobile-tablet on` en ~/.config/hypr/omamobile.lua y se carga AL FINAL de
-- hyprland.lua (bloque marcado), después de tablet.lua, así que lo que se repite aquí gana.
-- `omamobile-tablet off` quita el bloque y este fichero.
--
-- Origen: derekross/omamobile, packages/omamobile-shell/hypr/phone.lua, líneas 9-90 (MIT).
-- Se deja fuera a propósito (ver PLAN-MIGRACION.md, fase 2):
--   teclas de encendido/volumen (siguen uke-power-button / uke-vol-key), bloqueo al arrancar,
--   key/mouse_move_enables_dpms, reglas de squeekboard, reenvío de Alt+Tab, onboarding,
--   y los huecos/bordes globales a 0 (tablet.lua ya los pone a 0 con una sola app y
--   deja 3/6/3 al dividir, que es lo que quieres conservar).

-- Apps a pantalla completa entre la barra y la píldora, como en Android. Las ventanas que
-- Omarchy hace flotar por la etiqueta floating-window dejan de flotar.
hl.window_rule({ name = "omamobile-sin-flotar", match = { class = ".*" }, tag = "-floating-window" })
hl.window_rule({ name = "omamobile-maximizar", match = { class = ".*" }, maximize = true })
-- ...salvo el salvapantallas, que va a pantalla completa por encima de las barras.
hl.window_rule({ name = "omamobile-salvapantallas-1", match = { class = "^org.omarchy.screensaver$" }, maximize = false })
hl.window_rule({ name = "omamobile-salvapantallas-2", match = { class = "^org.omarchy.screensaver$" }, fullscreen = true })

-- Todas las ventanas opacas (con 0.985/0.96 de Omarchy el inicio se transparentaba por detrás).
hl.window_rule({ name = "omamobile-opacas", match = { class = ".*" }, tag = "-default-opacity", opacity = "1 1" })

-- Al cerrar la ventana maximizada, la siguiente del escritorio vuelve a ocupar la pantalla.
hl.config({ misc = { exit_window_retains_fullscreen = true } })

-- Los diálogos modales conservan su tamaño, centrados y nunca más grandes que la pantalla.
hl.window_rule({
  name = "omamobile-modales",
  match = { modal = true },
  maximize = false,
  float = true,
  center = true,
  max_size = { "(monitor_w)", "(monitor_h)" },
})
-- Archivos (folio, y su selector vía portal desde Omarchy 4.6.0; antes Nautilus), terminales de
-- Omarchy y Tensaku: maximizados. folio-preview (vista rápida con Espacio) sigue flotando.
hl.window_rule({ name = "omamobile-archivos", match = { class = "^(folio|folio-chooser)$" }, float = false, maximize = true })
hl.window_rule({
  name = "omamobile-terminales-omarchy",
  match = { class = "^(org\\.omarchy\\.(terminal|bash|btop)|TUI\\.float)$" },
  float = false,
  maximize = true,
})
hl.window_rule({ name = "omamobile-tensaku", match = { class = "^dev.tensaku.Tensaku$" }, float = false, maximize = true })

-- Imagen en imagen: pequeña, arriba a la derecha bajo la barra.
hl.window_rule({
  name = "omamobile-pip",
  match = { tag = "pip" },
  maximize = false,
  size = { 300, 169 },
  move = { "(monitor_w-window_w-8)", "(monitor_h*0.08)" },
})

-- Cambio de app: fundido de 200 ms (sustituye el "slide" de tablet.lua, decisión del 5-dic).
pcall(hl.curve, "omamobileWorkspaceFade", { type = "bezier", points = { { 0.23, 1 }, { 0.32, 1 } } })
pcall(hl.animation, { leaf = "workspaces", enabled = true, speed = 2, bezier = "omamobileWorkspaceFade", style = "fade" })

-- ---------------------------------------------------------------- pantalla dividida
-- uke_dividir() de tablet.lua, adaptado a ventanas maximizadas. Hyprland solo deja una
-- ventana maximizada por escritorio, así que al juntar dos apps se les quita ese estado
-- (como hace `omamobile-launch show-with`, el "mantener una tarjeta" de recientes) y al
-- separarlas la activa vuelve a maximizarse. Sustituye a la función de tablet.lua porque
-- este fichero se carga después; el gesto (pellizco de 3 dedos) no cambia.
local function omamobile_tiled_on(ws_id, skip)
  local r = {}
  for _, w in ipairs(hl.get_windows()) do
    if w.workspace and w.workspace.id == ws_id and not w.floating and (not skip or w.address ~= skip.address) then
      r[#r + 1] = w
    end
  end
  return r
end

local function omamobile_set_state(w, internal)
  hl.dispatch(hl.dsp.focus({ window = w }))
  hl.dispatch(hl.dsp.window.fullscreen_state({ internal = internal, client = 0 }))
end

function uke_dividir()
  local ws = hl.get_active_workspace()
  if not ws or ws.special then return "sin escritorio" end
  local act = hl.get_active_window()
  local here = omamobile_tiled_on(ws.id)
  if #here >= 2 then
    for _, w in ipairs(here) do
      if not act or w.address ~= act.address then
        hl.dispatch(hl.dsp.window.move({ workspace = "empty", follow = false, window = w }))
      end
    end
    if act then omamobile_set_state(act, 1) end
    return "unidas"
  end
  local best
  for _, w in ipairs(hl.get_windows()) do
    if not w.floating and w.workspace and w.workspace.id ~= ws.id and not w.workspace.special
       and (not best or w.focus_history_id < best.focus_history_id) then
      best = w
    end
  end
  if not best then return "no hay otra app" end
  if act then omamobile_set_state(act, 0) end
  hl.dispatch(hl.dsp.window.move({ workspace = ws.id, follow = false, window = best }))
  omamobile_set_state(best, 0)
  if act then hl.dispatch(hl.dsp.focus({ window = act })) end
  return "divididas"
end
