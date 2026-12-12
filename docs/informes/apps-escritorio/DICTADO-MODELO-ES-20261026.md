# Dictado en español: qué motor usar en el teclado de la uke — 26-oct-2026

> Solo investigación. No se ha instalado nada ni tocado la tablet (solo lectura: `/etc/uke/dictado.conf`,
> `uke-dictar`, `/usr/local/share/uke/dictado/`, `pacman -Ss`, `/proc/cpuinfo`, `free`).
> Todo dato con fecha de medición o URL. Lo que no está medido aquí va marcado como «sin medir».

## 0. Qué hay hoy (verificado en la tablet, 26-oct)

- **Botón 🎙 Voz del OSK** (`deploy/touch-mode/fork/Keyboard.qml`, `Service.qml`) → `uke-dictar run|stop` (`/usr/local/bin/uke-dictar`, fuente: `deploy/dictado/uke-dictar`).
- **Motor activo: Parakeet TDT 0.6B v3 int8** vía **sherpa-onnx 1.13.8** (binario propio `uke-asr`, C-API).
  `/etc/uke/dictado.conf`: `MOTOR=parakeet`, `HILOS=4`, `TASKSET="taskset -c 3-6"` (cores A720).
  Alternativa ya instalada: `MOTOR=whisper` con whisper.cpp (`whisper-cli`) y los modelos `ggml-small-q5_1`, `ggml-base-q5_1`, `ggml-large-v3-turbo-q5_0`.
- Modelo en `/usr/local/share/uke/dictado/modelos/parakeet/`. Ni sherpa-onnx ni whisper.cpp están en los repos de Arch ARM de la tablet (`pacman -Ss` solo da `onnx`, `vosk-api`, `python-vosk`).
- **Procesado:** el audio se graba con `pw-record` (16 kHz mono) mientras se habla; `uke-asr` se carga durante la grabación y la transcripción se hace **al pulsar «■ Parar»** (no hay texto parcial mientras se habla).

### Medidas propias ya existentes (`docs/informes/apps-escritorio/RESTO-APPS-DICTADO-20261022.md` §4.1, banco `deploy/dictado/bench.sh`)

Corpus: 8 frases MLS español split test (113 s, voz leída). WER con `wer.py` (sin tildes ni puntuación). RTF = tiempo de proceso / duración.

| Motor (tablet, 22-oct) | Núcleos | WER | RTF | RSS pico |
|---|---|---|---|---|
| Parakeet TDT 0.6B v3 int8 (**activo**) | 4 × A720 | **0,024** | **0,094** | 1,13 GB |
| whisper.cpp large-v3-turbo q5_0 | 5 | 0,028 | 5,14 | 0,81 GB |
| whisper.cpp small q5_1 | 5 | 0,056 | 1,16 | 0,48 GB |
| whisper.cpp base q5_1 | 5 | 0,116 | 0,41 | 0,21 GB |

Lectura: con 8 frases (113 s) una diferencia de 0,4 pp (Parakeet vs turbo) **es ruido**; el turbo empata en calidad y es ~55 veces más lento, así que queda descartado. Small tiene un WER el doble y RTF 1,2 (no sirve para «en tiempo real» con frases largas).

**Dato de hardware que cambia el margen de RAM:** `free -h` en la tablet (26-oct) da **7,3 GiB totales**, 4,6 GiB usados y 2,7 GiB disponibles en ese momento, no los ~12 GB del encargo. Parakeet necesita ~1,1 GB mientras dicta: cabe, pero un modelo de 2 GB+ ya es arriesgado con el resto de apps abiertas (Firefox, Navidrome, Immich…).

## 1. Candidatos y datos

Las cifras de WER de cada fabricante usan **su** conjunto y normalización: no son comparables entre sí ni con el banco propio.

| Candidato | Español (WER publicado) | Tamaño / RAM | Velocidad en ARM | Streaming | Paquete / compilación | Licencia | Fecha de dato |
|---|---|---|---|---|---|---|---|
| **Parakeet TDT 0.6B v3** (activo) | FLEURS **3,45 %**, MLS 4,39 % (tarjeta NVIDIA); **2,4 %** en el banco propio (n=8) | int8 ~1,1 GB RSS medido | **RTF 0,094** medido (4 A720) → ~10× tiempo real | No (decodifica al parar) · con punt. y mayúsculas | sherpa-onnx 1.13.8 **a mano** (tarball aarch64 + `uke-asr`, ya hecho) | CC-BY-4.0 | HF card (publicada 14-ago-2025), consultada 26-oct-2026: https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3 |
| **Nemotron 3.5 ASR Streaming 0.6B** (NVIDIA, multilingüe) | FLEURS es: **4,87** (80 ms) · 4,39 (320 ms) · **4,11** (1,12 s), NVIDIA-reportado | int8 dinámico ~0,7 GB, fp32 4,7 GB (export comunitaria, 320 ms) | RTF 0,263 fp32 en x86 CPU sin especificar (dato de terceros) → **sin medir en ARM** | **Sí**, chunks 80/160/320/560/1120 ms | sherpa-onnx «soportado en master» (discusión HF, sin verificar en 1.13.8); también ONNX comunitario (numpy+onnxruntime) | OpenMDW-1.1 | HF card (06/04/2026): https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b ; export: https://github.com/codavidgarcia/nemotron-3.5-asr-streaming-onnx |
| **Canary-1B-v2** (NVIDIA) | FLEURS es **2,90 %** (paper, tabla por idioma; el 8,40 % de la tarjeta es la media de 25 idiomas) | 1B params; GGUF comunitario Q4_K_M 701 MB, F16 1,8 GB | **sin medir**; ~1,7× más parámetros que Parakeet → RTF estimado ~0,15–0,2 (hipótesis) | No (por lotes) | sherpa-onnx: soporte NeMo-Canary **no verificado**; GGUF vía llama.cpp-like no probado | CC-BY-4.0 | arXiv 2509.14128 (sep-2025): https://arxiv.org/abs/2509.14128 ; tarjeta: https://huggingface.co/nvidia/canary-1b-v2 |
| **Moonshine v2 Small Streaming (es)** | 4,9 % WER (400 clips propios de Moonshine, **no** FLEURS) | 123 M params, RAM baja (sin medir) | **sin medir** | **Sí** (ergodic streaming encoder) | sherpa-onnx lista Moonshine v2 con **español**; nombre del modelo ES en sherpa: `sherpa-onnx-moonshine-base-es-quantized-2026-02-27` (streaming/int8 no confirmados) | MIT según docs de Moonshine Voice (fuente contradictoria: la PR de speedofsound dice «Community License» para otros idiomas) | docs Moonshine Voice (feb-2026): https://moonshine-voice.readthedocs.io/en/stable/models/available-models/ ; sherpa: https://k2-fsa.github.io/sherpa/onnx/moonshine/index.html |
| **Moonshine v2 Tiny Streaming (es)** | 6,2 % WER (mismo test) | 34 M params (~40 MB int8 en inglés) | **sin medir** | Sí | ídem | MIT (ídem, verificar) | ídem |
| **Vosk es-0.42 (grande)** | WER de registro de terceros: CV 7,50 %, mTEDx 10,05 %, **MLS 5,84 %** (no verificado en la fuente oficial) | ~1,4 GB disco; RAM 300 MB+ | **sin medir**; Kaldi, pensado para CPU y Pi | **Sí** (streaming nativo) | **`pacman -S vosk-api`** (`extra/vosk-api 0.3.50-5`, visto en la tablet): sin compilar. Modelo a mano | Apache-2.0 (código); licencia del modelo: verificar | https://huggingface.co/mychen76/vosk-models (registro) ; https://alphacephei.com/vosk/models |
| Vosk es-0.42 (pequeño) | sin WER encontrado | ~39 MB | sin medir | Sí | ídem | ídem | ídem |
| whisper.cpp small / base / turbo | medido en banco propio (ver §0) | 0,2–0,8 GB | medido (ver §0) | No (por lotes) | ya instalado (`whisper-cli`) | MIT | — |
| faster-whisper / CTranslate2 | no medido en la tablet; sin ventaja medida sobre whisper.cpp en ARM | — | Pi 5, turbo «1,5×» según blog (ambiguo) | No | pip / compilación; no está en repos Arch | MIT | https://localaimaster.com/blog/faster-whisper-guide (no fiable) |
| Distil-Whisper | **solo inglés** en los checkpoints oficiales; el multilingüe comunitario (bofenghuang, 7 idiomas) está por debajo de turbo | — | — | — | — | MIT | HF discussions de distil-large-v3 |
| sherpa-onnx zipformer español (streaming) | **no hay** modelo oficial de palabras en español; solo un comunitario que saca fonemas IPA | — | — | — | — | — | docs sherpa (sin ES) |

Notas de datos:
- Ninguna fuente publica WER de **Moonshine v2** ni de **Nemotron** en *nuestro* tipo de voz (lectura de LibriSpeech/MLS ES con micro de tablet). Lo único comparable es el banco propio, y solo para los motores ya instalados.
- Parakeet es el mejor de los medidos en la tablet y tiene la mejor relación calidad/RTF de los candidatos publicados (FLEURS 3,45 % vs 4,11–4,87 % de Nemotron, 2,90 % de Canary).
- Ningún candidato tiene **puntuación y mayúsculas** salvo Parakeet, Canary, Whisper y Nemotron (este último sin confirmar). Vosk devuelve texto en minúsculas sin puntuación (comportamiento conocido del modelo; no medido aquí).

## 2. Recomendación

**Principal: mantener Parakeet TDT 0.6B v3 int8 (sherpa-onnx) como motor por defecto.** Es el único candidato con calidad medida en la tablet, RTF 0,094 con 4 núcleos, 1,1 GB de RAM solo mientras se dicta, y puntuación/mayúsculas. Cualquier cambio tiene que ganarle en el mismo banco; con 8 frases, no conviene cambiar por diferencias menores de 1 pp.

**Alternativa a probar: Nemotron 3.5 ASR Streaming 0.6B int8 (sherpa-onnx).** Es el único candidato que combina **streaming real** (texto mientras se habla, útil para frases largas y para ver errores pronto) con un tamaño similar al de Parakeet, y tiene soporte español (es-US y es-ES). Pega: su FLEURS español (4,1–4,9 %) es peor que el de Parakeet (3,45 %) y no hay medida en ARM. Solo merece el cambio si en el banco propio iguala el WER de Parakeet con RTF < 0,3 en 4 A720.

Fuera de la carrera por ahora:
- **Canary-1B-v2**: el mejor WER español publicado (FLEURS 2,90 %), pero 1B de parámetros y sin soporte verificado en sherpa-onnx. Solo si se confirma el soporte y el RTF en la tablet.
- **Moonshine v2 Small/Tiny (es)**: buena opción ligera y de streaming (MIT según docs) para A520 o para dictar sin saturar la RAM; calidad publicada más baja que Parakeet y sin medir en la tablet.
- **Vosk es-0.42**: lo único instalable con `pacman` (`vosk-api`), pero WER de terceros 5,8–10 % y sin puntuación. Sin ventaja sobre Parakeet.
- **whisper.cpp turbo**: descartado (RTF 5,1). **Distil-Whisper** y **zipformer ES**: no hay modelo español utilizable.

## 3. Integración con el botón 🎙 actual

- El OSK no cambia: sigue `toggleDictation` → `uke-dictar run` → `texto <frase>` → `commit_string`.
- `uke-dictar` ya tiene el conmutador `MOTOR=` en `/etc/uke/dictado.conf`. Añadir `MOTOR=nemotron` (o `moonshine`) es una rama nueva en `transcribe()` y en el bloque `run` (como la de parakeet con `coproc`), con su propio binario `uke-asr-online` contra la C-API de sherpa (`SherpaOnnxCreateOnlineRecognizer`, `AcceptWaveform`, `Decode`, `GetResult`).
- Con streaming se puede mostrar texto parcial en la cabecera del OSK (`dictMsg`) sin cambiar el insertado final. Eso es mejora de UX, no requisito.
- Reversión: `MOTOR=parakeet` en el conf; el binario y los modelos nuevos se quedan en `/usr/local/share/uke/dictado/` sin afectar.

## 4. Pasos propuestos (NO ejecutados)

1. **Descarga y sha256 en el PC** (`~/backups/uke-dictado-modelos/`, añadir a `SHA256SUMS`): tarball de sherpa-onnx del mismo tag 1.13.8 si hay que compilar un binario nuevo (o confirmar que la C-API online está en la libs ya instaladas), modelo Nemotron int8 (formato sherpa) y, opcional, Moonshine ES. Verificar que el archivo de sherpa existe (no confirmado en esta investigación).
2. **Preregistrar en el ledger de dictado** (no aplica un flash, pero el criterio es el mismo): WER objetivo ≤ 0,024 en el banco de 8 frases, RTF < 0,3 con 4 A720, RSS < 1,5 GB, y un dictado de prueba real con voz del dueño.
3. **Banco en la tablet con turno `pantalla`** no hace falta (solo CPU, sin pantalla): `uke-turno` `sistema` solo si se instala algo; el banco se ejecuta con `bench.sh` adaptado (`bench.sh` ya acepta motor/modelo/hilos/`taskset`). Mismo `wer.py` y mismo `test/ref.tsv`.
4. **Probar** Nemotron int8 con 320 ms y 1120 ms; Moonshine Small ES si el paso 3 de Nemotron da RTF > 0,3.
5. **Si gana**: rama `MOTOR=` nueva, `deploy.sh` con revert, prueba de dictado con voz real del dueño (3 frases largas + 1 corta) y actualizar `docs/proyecto/ESTADO-VIVO.md`.
6. **Si no gana**: no cambiar nada; Parakeet se queda.

## 5. Pendientes y dudas

- Confirmar en la tablet que `sherpa-onnx` 1.13.8 incluye la C-API de streaming (`libsherpa-onnx-c-api.so` del tarball ya instalado: `nm -D ... | grep OnlineRecognizer`). Esto es de solo lectura y no se ha hecho aquí.
- Medir RTF real en ARM de Nemotron y Moonshine (los datos de RTF de este informe son de x86 o de terceros).
- Licencia de Moonshine ES: las dos fuentes contradicen (MIT vs Community License). Leer el `LICENSE` del modelo antes de usarlo.
- Memoria: el dato de 7,3 GiB frente a los ~12 GB del encargo hay que confirmarlo con el dueño; cambia el margen para modelos de 1 GB+.
- El banco de 8 frases es pequeño: para decidir entre motores con diferencias < 1 pp conviene un banco de 30–50 frases (MLS test es ES) o pruebas de dictado reales.

Fuentes (todas consultadas el 26-oct-2026):
- https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3
- https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b
- https://github.com/codavidgarcia/nemotron-3.5-asr-streaming-onnx
- https://huggingface.co/nvidia/canary-1b-v2
- https://arxiv.org/abs/2509.14128
- https://moonshine-voice.readthedocs.io/en/stable/models/available-models/
- https://k2-fsa.github.io/sherpa/onnx/moonshine/index.html
- https://huggingface.co/mychen76/vosk-models
- https://alphacephei.com/vosk/models
- Medidas propias: `docs/informes/apps-escritorio/RESTO-APPS-DICTADO-20261022.md` §4.1; `deploy/dictado/out/*.tsv`.
