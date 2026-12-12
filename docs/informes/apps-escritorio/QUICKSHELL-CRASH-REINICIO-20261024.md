# Cuelgue (SIGSEGV) de quickshell al reiniciar el shell — 24-oct-2026

Sesión lateral (diagnose-crash). **Solo lectura en la tablet**: no se reinició el shell, no se tocó
la pantalla y no se editó `/usr/share/omarchy`. Medido el 24-oct-2026 03:00–03:15 por USB
(`root@192.168.42.129`).

## Resumen

- **Qué falla:** la instancia **nueva** de `quickshell -n -p /usr/share/omarchy/shell` muere con
  SIGSEGV en el hilo **`QQmlThread`** (el hilo del cargador de tipos QML de Qt) durante el arranque,
  justo después de «Configuration Loaded», mientras se cargan los plugins de usuario.
- **Causa (demostrada por los logs + desensamblado):** una **carrera de datos en el `QmlScanner` del
  quickshell parcheado por Omarchy**. El interceptor de URLs (`QsUrlInterceptor::intercept`) de este
  build llama a `QmlScanner::scanDir()` para directorios de fuera de la raíz del config (los plugins
  de `~/.config/omarchy/plugins/…`). Ese interceptor lo ejecuta Qt **también desde el `QQmlThread`**
  (cargas asíncronas), mientras el hilo principal escanea otros plugins (cargas síncronas). El
  escáner no tiene ningún cerrojo: `scannedDirs` (`QVector<QDir>`) se recorre en un hilo mientras el
  otro hace `push_back` y lo realoja ⇒ se lee un `QDir` liberado ⇒ SIGSEGV en `comparesEqual(QDir, QDir)`.
- **¿serpbar es culpable?** **No es el bug, pero sí el detonante más probable.** serpbar es la
  **barra** activa (no la de serie), y `shell.qml` carga la barra con un `Loader { asynchronous: true }`
  ⇒ sus 95 directorios / 302 `.qml` se escanean en el `QQmlThread` en paralelo con los servicios de
  plugins (`Qt.createComponent(url, Component.PreferSynchronous)`, hilo principal). Con la barra de
  serie no habría esta carga asíncrona grande de un plugin de usuario. Los cuatro cuelgues ocurren en
  la fase de plugins de usuario, y el último log muestra omaplug, OmaScale o serpbar según el caso.
- **No tiene relación** con los cambios táctiles de serpbar (`adapt-serpbar.py`) ni con los avisos
  `hideTooltip … is not a function` (estos los emite la instancia **vieja** al desmontarse; el
  cuelgue es de la nueva y ocurre en el escáner, antes de crear esos objetos).

## Evidencia

### 1. Cuántas veces y con qué versiones

`coredumpctl list` (tablet): quickshell SIGSEGV el **22-oct 22:21:05** (PID 144977), **23-oct 18:07:19**
(3282), **23-oct 18:23:44** (11368) y **24-oct 01:13:03** (51285). Los informes de quickshell en
`/home/omarchy/.cache/quickshell/crashes/` (`5p33misbnt`, `h123gbdnt`, `il8g7cdnt`, `ue31o5vdnt`)
tienen **la misma pila** en los cuatro. Versión: `Quickshell 0.3.2 (revision 2b4501a2…, distributed
by Omarchy)`, Qt 6.12.0, paquete `quickshell 0.3.2.r7.g2b4501a-1` (Packager «Omarchy
<USUARIO@example.invalid>», build 17-oct). Los dos informes del 20-oct (`fd1nt17nt`, `fd1mia7nt`, Qt 6.11.2)
son **otro fallo distinto** (`QQuickItem::mapToScene` en el menú contextual sintetizado desde un
evento de tableta) y no se tratan aquí.

### 2. Backtrace (informe de quickshell `ue31o5vdnt/report.txt`, igual en los 4)

```
Signal: Segmentation fault (11)   Crashed process ID: 51285   (hilo "QQmlThread")
#0  linux-vdso.so.1                                  (marco de señal)
#1  comparesEqual(QDir const&, QDir const&)          libQt6Core.so.6
#2  quickshell+0x34c757   QmlScanner::scanDir  → bucle scannedDirs.contains(dir)   [reconstruido]
#3  quickshell+0x34b0df   QmlScanner::scanQmlFile → scanDir(dir del import)          [reconstruido]
#4  quickshell+0x34d3d3   QmlScanner::scanDir  → scanQmlFile                          [reconstruido]
#5  quickshell+0x35206b   QsUrlInterceptor::intercept → scanner->scanDir(...)         [reconstruido]
#6  libQt6Qml.so.6
#7  QQmlTypeLoader::interceptUrl(QUrl const&, QQmlAbstractUrlInterceptor::DataType) const
#8–#9 libQt6Qml.so.6
#10 QQmlImports::resolveType(...)
#11 QQmlImports::resolveType(...)
#12–#13 libQt6Qml.so.6
#14 QQmlTypeLoader::setData(QQmlRefPointer<QQmlDataBlob> const&, QQmlDataBlob::SourceCodeData const&)
#15 QQmlTypeLoader::setData(..., QByteArray const&, QQmlTypeLoader::DataOrigin)
#16 QQmlTypeLoader::networkReplyFinished(QNetworkReply*)
#17–#19 libQt6Qml.so.6
#20 QCoreApplication::notifyInternal2  #21 sendPostedEvents  … g_main_context_iteration
#26 QEventDispatcherGlib::processEvents  #27 QEventLoop::exec  #28 QThread::exec()
```

`coredumpctl info 51285` y `eu-stack` sobre el core sólo dan el marco del manejador de cuelgues de
quickshell (el core es del proceso tras re-lanzar la señal: un hilo, `raise` → vdso →
`quickshell+0x34c758`). El binario está **stripped** y ALARM/Omarchy no publican debuginfod para
aarch64, así que los nombres de los marcos #2–#5 se **reconstruyeron** así (no son símbolos):

- `0x34c6ec` es una función que recorre un array de punteros con paso 8 llamando a un comparador
  (`blr x24`) y sale si da verdadero: es `scannedDirs.contains(dir)` al principio de `scanDir`
  (fuente upstream `src/core/scan.cpp:44-46`). El marco #2 está en ese bucle (`0x34c754 blr x24`).
- `0x34b0dc bl 0x34c6ec` (marco #3) y `0x34d3d0 bl 0x34a260` (marco #4) son la recursión
  `scanDir → scanQmlFile → scanDir`; esas funciones referencian las cadenas «Scanning directory»,
  «Scanning qml file», «Found imports», «Synthesizing qmldir for directory».
- Marco #5: en la función que contiene las cadenas «Rewrote root intercept», «Blackholed import URL»,
  `qrc:/qs-blackhole` (= `QsUrlInterceptor::intercept`), la secuencia
  `QFileInfo(QString)` → `absoluteFilePath()` → `QFileInfo::dir()` → `blr` a la entrada de GOT
  `0x66ff28`, cuyo contenido es **`0x34c6ec`** (= `scanDir`), con `x0 = [this+0x10]` (el escáner).

**Esto no existe en quickshell upstream**: en la misma revisión `2b4501a` (clon de
`github.com/quickshell-mirror/quickshell`), `src/core/qsintercept.cpp` sólo reescribe URLs y nunca
llama al escáner, y `scanDir` sólo se usa dentro de `scan.cpp`. El binario de la tablet contiene la
cadena `//@ pragma OmarchyLoadPatch`, que es la primera línea de `/usr/share/omarchy/shell/shell.qml`
(omarchy 4.0.6-1). El quickshell del PC (x86, upstream) no contiene esa cadena. ⇒ **El escaneo
perezoso desde el interceptor es un parche de Omarchy.** No se ha localizado el código fuente del
parche (sin `gh` ni acceso a la API de GitHub sin autenticar); la conclusión sale del binario.

### 3. Los dos hilos escanean a la vez (prueba directa en el log)

`quickshell log -r '*.debug=true' ue31o5vdnt/log.qslog.log` (líneas 688–698):

```
Scanning directory ".../shell/plugins/services/media"
Scanning qml file  ".../services/media/BarWidget.qml"
Found imports QList(".../shell/Ui", ".../shell/Commons", ".../shell/Commons")
Scanning directory "~/.config/omarchy/plugins/USUARIO.serpbar/dist/quickshell/singletons/system"   ← otro escaneo
Scanning qml file  ".../singletons/system/AppMatcher.qml"
Scanning qml file  ".../services/media/Service.qml"                                               ← sigue el primero
Found imports QList("AppMatcherInternal.js")
Found imports QList("MediaModel.js")
Synthesized qmldir for ".../shell/plugins/services/media"
```

`media/BarWidget.qml` sólo importa `Ui` y `Commons`, así que serpbar no es un import anidado suyo:
son **dos escaneos simultáneos**. Lo mismo en `h123gbdnt` (líneas 667–681: `panels/weather`
entrelazado con `serpbar/.../singletons/system`). En un solo hilo la recursión de `scanDir` no
puede reventar en `contains()` (cada llamada recorre el vector de nuevo), así que el fallo en ese
bucle sólo se explica por una escritura concurrente (o un escáner destruido, que no aplica: es el
arranque de un proceso nuevo, sin recarga de generación — `QS_DISABLE_FILE_WATCHER=1`).

### 4. Quién carga qué hilo (shell.qml, solo lectura)

- Barra de plugin: `Loader { id: pluginBarLoader; source: shell.activeBarSourceUrl; asynchronous: true }`
  (línea ~254) ⇒ serpbar se compila en el `QQmlThread` (marco #16 `networkReplyFinished`: las URL
  `qs:` se tratan como red ⇒ carga asíncrona).
- Servicios de plugins: `Qt.createComponent(url, Component.PreferSynchronous)` (línea 917) ⇒ hilo
  principal (bitwarden, OmaScale, omaplug…).
- Paneles: `Loader { asynchronous: true }` (línea ~1341), también en el `QQmlThread`.

Tamaño de lo que se escanea por plugin (tablet): serpbar **302 `.qml` / 95 dirs**, omaplug 15/25,
omascale 2/18, el resto ≤ 12/2. serpbar alarga mucho la ventana de la carrera.

## Por qué «solo al reiniciar»

Hipótesis (no verificada): es una carrera de temporización; ocurre en el arranque de cualquier
instancia, pero el arranque en frío tiene otro reparto de tiempos (cachés de disco frías, otros
servicios compitiendo) que hace menos probable el solape. 4 cuelgues en ~3 días; no se ha medido la
tasa por reinicio. aarch64 (orden de memoria más débil, CPU más lenta que el portátil) puede
hacerla más visible que en x86.

## Arreglo propuesto

1. **Arreglo real (en el parche de Omarchy sobre quickshell):** serializar el escáner. Lo mínimo:
   un `QRecursiveMutex` (recursivo porque `scanDir → scanQmlFile → scanDir`) que tome
   `QsUrlInterceptor::intercept` alrededor de la llamada a `scanDir`, el mismo cerrojo en todo
   acceso a `scannedDirs`/`fileHashes`/`fileIntercepts`. Ojo: `QsInterceptNetworkAccessManager`
   guarda `fileIntercepts` **por referencia** (`const QHash<QString, QString>&`,
   `src/core/qsintercept.hpp:62,77` upstream) y lo lee desde el hilo de red/cargador, así que el
   escaneo perezoso, al añadir qmldirs sintetizados, también compite con esas lecturas: hay que
   cubrirlas con el mismo cerrojo. Alternativa sin cerrojos: escanear en el hilo principal **todas**
   las raíces de plugins instalados antes de cargar el `ShellRoot`, de modo que el interceptor nunca
   escriba. Aquí el marco #7 (`QQmlTypeLoader::interceptUrl`) corre en `QQmlThread`: el interceptor
   se llama desde varios hilos y tiene que ser seguro entre hilos.
2. **Reportarlo a Omarchy** (es su parche, dentro de su ámbito: «el shell Quickshell y sus
   plugins»). **No se ha abierto ninguna incidencia**: requiere el OK del dueño y `gh` autenticado
   (no hay `gh` en el PC). Borrador: título «quickshell (OmarchyLoadPatch): SIGSEGV in QQmlThread —
   QmlScanner::scanDir called from QsUrlInterceptor without locking»; cuerpo = §Resumen + backtrace
   + las 9 líneas entrelazadas del log. Antes, buscar duplicados en `basecamp/omarchy`.
3. **Mitigación local (sin tocar `/usr/share/omarchy`), sin probar:**
   - El manejador de cuelgues de quickshell **ya re-lanza** el shell; lo que molesta es el diálogo
     «Quickshell has crashed» que queda debajo. Un envoltorio `uke-restart-shell` =
     `omarchy restart shell` + vigilar ~15 s si aparece el proceso del informe de cuelgues
     (quickshell con `__QUICKSHELL_CRASH_DUMP_PID` en su entorno) y cerrarlo, dejando el informe
     en `~/.cache/quickshell/crashes/`. Necesita turno de pantalla para probarlo.
   - **No** usar `QS_DISABLE_CRASH_HANDLER=1`: quita también el re-lanzado, y el shell se quedaría
     muerto.
   - Reducir la probabilidad: volver a la barra de serie lo evitaría casi seguro, pero renuncia a
     serpbar (decisión del dueño, no recomendada salvo que el diálogo moleste mucho).
4. **Reconstruir quickshell localmente** con el cerrojo del punto 1 (paquete propio en la tablet):
   posible, pero exige el PKGBUILD y el parche de Omarchy (no localizados) y desviarse del paquete
   oficial. Sólo con orden del dueño.

## Pendiente / no verificado

- Nombres de los marcos #2–#5: reconstruidos del desensamblado, no simbolizados (no hay símbolos
  de depuración para este build aarch64).
- Fuente del parche `OmarchyLoadPatch`: no localizada.
- Reproducción controlada (reinicios en bucle midiendo la tasa): no hecha, exige turno de pantalla.
- El diálogo de cuelgue que quedó abierto el 24-oct 01:13 no se ha cerrado desde aquí.
- Copias de los informes de cuelgue: en la tablet, `/home/omarchy/.cache/quickshell/crashes/`. El
  core extraído para `eu-stack` se borró al terminar (`/root/crash-*.core`).
