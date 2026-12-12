# Batería, consumo y carga de uke en OMARCHY (Linux): mapa de referencia (26-oct-2026)

Complementa `ANDROID-BATERIA-MAPA-20261020.md` (el mismo hardware medido en Android/HyperOS).
Todo lo de aquí es **Linux/Omarchy**, medido sobre el servicio propio `uke-bateria-log`
(`/var/log/uke-bateria/AAAA-MM-DD.csv`, una fila por minuto, 26 campos), del **19-oct 10:15 al 26-oct 12:10**:
**4051 muestras** en 7 días. Script de análisis: `auditoria/bin/analiza-bateria.py` en la tablet;
salida bruta en `auditoria/logs/analisis-bateria.txt`.

Hardware: Xiaomi uke (OMARCHY 4.0.6, kernel `7.2.9-senemos.1.4054.3-ouke8`, Qualcomm SC8280XP),
PMIC `xiaomi,uke-pmic-glink` con los drivers `qcom_battmgr` + `pmic_glink`.

## 1. Paquete y unidades (el dato que cuesta adivinar)

| Magnitud | Valor | Lectura |
|---|---|---|
| `model_name` | `O82_8850mah_45w` | **8850 mAh / 33,96 Wh** |
| `charge_full` (sysfs) | 8 850 000 | **µAh**, no µWh |
| `charge_counter` (sysfs) | 3 645 000 (41 %) | µAh → 13,92 Wh a 3,84 V ✓ |
| `charge_full_design` | 8 850 000 | = `charge_full`: **diseño = actual**, sin degradación registrada |
| Ciclos | 94 | |
| SOH / resistencia interna | 100 % / **55,5 mΩ** | 55 mΩ es alto para celda nueva |
| Temperatura / OCV | 25,0 °C / 4,06 V | Vmax 4,48 V → celda de alta tensión (FV) |

El driver escribe **µAh** en `POWER_SUPPLY_CHARGE_FULL`/`CHARGE_COUNTER` (el kernel los documenta en µWh).
Por eso `charge_full` parecía "8,85 Wh" cuando la batería real es de **33,96 Wh**.
UPower lo resuelve solo: `energy-full: 33.9603 Wh` = 8850 mAh × 3,837 V.
El script propio `uke-bateria-lectura` ya lo tenía bien (`charge_uah`).

## 2. El firmware miente con el estado de carga (y con el signo de la corriente)

- El kernel informa `estado=Charging` el **76,5 %** del tiempo registrado; `Full` 15,0 %; `Discharging` solo **8,5 %**.
- Dentro de los tramos marcados `Charging`, el `charge_counter` **BAJA en el 34 % de los pares** de muestras.
- `current_now` va con el **signo invertido** respecto a la convención de Linux: descargando de verdad
  (contador cayendo, USB desconectado) aparece **negativo** (−138 431 µA) y `status=Charging`.
  Con carga rápida PD sí aparece positivo (≈ +4,4 A), como se verificó el 19-oct.
- **Única fuente fiable: `charge_counter` y su derivada.** `status` y el signo de `current_now` no sirven.
  Es lo que ya documenta `uke-bateria-lectura` en su cabecera.

Causa: con el cargador por un puerto **SDP de 500 mA** (el del PC, o un cable sin PD) la tablet no
mantiene la carga y el driver se queda en "Charging" mientras el contador baja.

## 3. Consumo por régimen (descargando)

| Régimen | n | W medio | W p90 | CPU % | T |
|---|---|---|---|---|---|
| Todas las muestras | 4050 | 0,49 | 2,50 | 8,5 | 24,7 °C |
| **Descargando** | 973 | **1,68** | 3,56 | 11,2 | 24,1 °C |
| perfil equilibrado | 604 | 2,19 | 3,86 | 11,6 | 25,3 °C |
| perfil rendimiento | 166 | 2,40 | 3,96 | 5,6 | 28,2 °C |
| perfil ahorro | 3280 | 0,08 | 1,27 | 8,0 | 24,4 °C |

(el perfil ahorro arrastra casi todas las muestras enchufadas, de ahí el 0,08 W)

### El brillo de pantalla es el factor dominante

| Brillo (descargando) | n | W medio | CPU % |
|---|---|---|---|
| 0–19 % | 775 | **1,23** | 10,7 |
| 20–39 % | 186 | **3,50** | 12,8 |
| 40–59 % | 12 | 2,56 | 16,4 |

Pasar de <20 % a 20–39 % **multiplica por 2,8** el consumo (1,23 → 3,50 W) con ~5 puntos de CPU extra.
Es el único ajuste que merece la pena.

### Frecuencias por perfil (el ahorro sí funciona)

| Perfil | L | M | P | GPU | CPU % | W |
|---|---|---|---|---|---|---|
| power-saver | 678 | 1089 | 582 MHz | 272 | 8,0 | 0,08 |
| balanced | 1100 | 1131 | 789 MHz | 314 | 11,6 | 2,19 |
| performance | 1901 | 2611 | 2803 MHz | 341 | 5,6 | 2,40 |

Comparados en las mismas condiciones (19-oct, `medidas-perfiles.csv`): equilibrado 1,25 W → rendimiento 2,30 W
(**+84 %**); en el histórico el salto medido es **+0,21 W**.

## 4. Autonomía real (sobre 33,96 Wh)

| Escenario | W | Autonomía |
|---|---|---|
| Pantalla <20 % de brillo | 1,23 | **≈ 27,6 h** |
| Descarga media observada | 1,68 | **≈ 20,2 h** |
| Brillo 20–39 % | 3,50 | **≈ 9,7 h** |
| Rendimiento + brillo alto | ~3,9 | ≈ 8,7 h |

El "8 h 24 m" del panel de Omarchy es una estimación **pesimista**.

**Aviso**: la batería apenas se ha ejercido — solo un **8,5 %** del tiempo registrado ha estado descargando
(5,8 h de 60 h). Con 94 ciclos y 55 mΩ de resistencia interna, estas cifras de autonomía son poco
representativas de uso real: hay que dejar la tablet desenchufada durante horas para validarlas.

## 5. Consumo por proceso (atribución por CPU, del propio logger)

| Proceso | apariciones | CPU % medio | CPU % máx |
|---|---|---|---|
| `xz` | 1 | 665,5 | 665,5 |
| `whisper-cli` | 1 | 450,4 | 450,4 |
| `git` | 1 | 298,5 | 298,5 |
| `WebKitWebProcess` | 1 | 107,5 | 107,5 |
| **`megapixels`** | **106** | **86,2** | **123,7** |
| `sshd-session` | 6 | 37,1 | 53,1 |
| `RDD Process` | 14 | 21,8 | 60,6 |
| `cava` | 7 | 14,3 | 18,3 |
| `python3` | 2935 | 12,3 | 78,0 |
| `Hyprland` | 814 | 12,0 | 54,6 |
| `claude-desktop` | 11 | 48,7 (con CPU alta) | — |
| `firefox` | 10 | 45,7 (con CPU alta) | — |

1. **`megapixels` (la app de cámara) quemaba 86 % de CPU de media durante 106 muestras**, con picos del 124 %.
   Es el mayor consumidor sostenido de la tablet y no aporta nada si no se está fotografiando.
   **No dejarla residentemente.**
2. **`whisper-cli` a 450 % de CPU**: transcripción de audio en paralelo.
3. `xz` (665 %) y `git` (298 %) son puntuales (empaquetado/clonado).
4. `python3` es el proceso **más persistente** (12,3 % de media en 2935 muestras): objetivo claro, algo corre
   en Python de forma continua (`uke-bateria-log`, `notas_sync.py`, `uke-touchd-pen.py`…).
5. `claude-desktop` con 48,7 % de CPU media cuando la CPU está alta. Ya desinstalado (ver
   `AUDITORIA-SERPBAR-20261026.md`).

## 6. Suspensión (s2idle): el dato que cierra la duda

`/var/log/uke-bateria/suspensiones.csv`: **36 tramos** medidos, con fuente de despertar e IRQ.

| | todos | **sin cargador (descarga)** |
|---|---|---|
| tramos | 36 | **13** |
| µAh/h en suspensión | mediana 0 | **mediana 0**, media 45 671, máx 297 087 |
| mW en suspensión | mediana 0 | **mediana 0**, media 178, máx 1 158 |
| duración | mediana 232 s | mediana 583 s, máx **24 402 s (6,78 h)**, suma 17,18 h |

**La suspensión en s2idle NO consume batería**: en el tramo más largo sin cargador (6,8 h) la pérdida fue del
**0,0 %**. Con la pantalla apagada y la CPU en reposo, la tablet no se drena en suspensión.

Despertares: `pmic_pwrkey` (29, botón de电源), `uke-lid-hall` (5, sensor de la funda),
`pm8xxx_rtc_alarm` (1), `volume_up` (1).

**Conclusión operativa**: suspender **no** es un problema de batería, es un problema de **usabilidad** (la tablet
se duerme sola a los 15 min y rompe el trabajo). Arreglarlo no cuesta batería; al contrario, quedarse despierto
consume 1,2–1,7 W.

## 7. Estado en vivo (26-oct 12:10, sin cargador)

| Magnitud | Valor |
|---|---|
| `capacity` | 41 % |
| `charge_counter` | 3 645 000 µAh (41,19 % exacto) |
| `status` | **Charging** ← falso (estaba descargando) |
| `current_now` | **−138 431 µA** (signo invertido) |
| V / OCV | 3,840 V / 4,06 V |
| UPower | discharging, 0,83 W, **16,7 h** restantes |
| Coherencia `capacity` vs contador | **OK** (41 vs 41,19 → Δ0,19 pt) |

## 8. Recomendaciones (por impacto)

1. **Brillo por debajo del 20 %** cuando no se usa el táctil: multiplica el consumo por casi 3.
2. **Apagar `megapixels`** (86 % de CPU sostenidos) salvo uso activo.
3. **Revisar `whisper-cli`** (450 %) y el `python3` permanente (12 % de media en 2935 muestras).
4. **Dejar la tablet desenchufada unas horas** para validar la autonomía real: con solo un 8,5 % del tiempo
   descargando, los números no son representativos.
5. **No confiar en `status`/`current_now`** para automatizar nada: usar `charge_counter`.
6. La **suspensión no gasta batería**: si la tablet se duerme sola, el problema es de uso, no de energía.
7. **Cargador**: el puerto **SDP de 500 mA** que ofrece el PC deja a la tablet en un régimen marginal; con
   carga rápida PD (45 W según el modelo) el régimen mejora mucho.

## 9. Datos brutos

- En la tablet: `/var/log/uke-bateria/*.csv(.gz)` (7 días), `medidas-perfiles.csv`, `suspensiones.csv`.
- Análisis: `/home/omarchy/auditoria/bin/analiza-bateria.py` → `/home/omarchy/auditoria/logs/analisis-bateria.txt`.
- Nota completa: `/home/omarchy/auditoria/notas/BATERIA.md`.
