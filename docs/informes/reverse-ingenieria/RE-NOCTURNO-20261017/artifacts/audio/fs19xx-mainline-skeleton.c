/* fs19xx-mainline-skeleton.c — BORRADOR NO COMPILADO del port mainline del
 * amplificador FourSemi FS16xx («fs19xx» comercial) de la Xiaomi Pad 7 (uke).
 *
 * Fuente: RE vendor fs19xx_dlkm.ko v4.0.7 (Ghidra uke-night-audio, 127 fns) +
 * blob fs19xx.fsm decodificado (ver fsm-blob-parser.py y fsm-blob-decoded*.txt
 * en este mismo directorio). Direcciones = offsets del .ko vendor.
 *
 * Decisiones de diseño (ver ADD2 §1.5):
 *  - NO se porta fsm_parse_preset: las tablas se pre-extraen del .fsm a C
 *    (el parser ya las vuelca; falta un --emit-c, TODO-1).
 *  - NO se usa request_firmware en el port mínimo: tablas horneadas.
 *  - Un solo codec component (como el vendor: solo el primer amp registra
 *    el DAI `fs16xx-aif`); los 4 amps comparten escena/volumen por software.
 *
 * TODOs marcados TODO-1..TODO-7 al final de cada sección.
 */
#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/regmap.h>
#include <linux/gpio/consumer.h>
#include <linux/regulator/consumer.h>
#include <sound/soc.h>

/* Registros duros (código, no del blob): HECHO por decompilado */
#define FS19XX_REG_DEVID	0x03	/* fsm_probe: (devid&0xFFF0)==0x5B0 */
#define FS19XX_REG_STATUS	0x0E	/* poll hasta 3/0x300 en reg_init */
#define FS19XX_REG_RESET	0x10	/* danza: 2,15ms,1 (reg_init); 0 (start_up); 1 (shut_down) */
#define FS19XX_REG_UNLOCK	0x11	/* 1 durante init; 0xEF en start_up; 0 en shut_down */
#define FS19XX_REG_RE25		0x14	/* re25<<1; re25 = info[2] del preset (0x102 en uke) */
#define FS19XX_REG_SRATE	0x17	/* bits 15:12 = srate (start_up), bit 11 = update */
#define FS19XX_REG_VOL_OLD	0x06	/* (vol<<8), variante bit5(dev_flags)==0 */
#define FS19XX_REG_VOL		0x16	/* (vol<<8)|0xC0, ó |0x80 si devid>>8==0x17 */
#define FS19XX_REG_STATE	0x30	/* 0x210 en start_up; 0x310 en shut_down */
#define FS19XX_REG_CHAN		0x4C	/* bit 3 (0x34c) según escena; ver pre_calib */
#define FS19XX_REG_PLL1		0xA1	/* +0xA2,0xA3: trío PLL por access_key; tabla en start_up */

/* srate (Hz) -> bits reg 0x17 (fs19xx_start_up @0x65e8): HECHO */
static const struct { int rate, bits; } fs19xx_srates[] = {
	{ 8000, 1 }, { 16000, 3 }, { 32000, 7 }, { 44100, 8 },
	{ 48000, 9 }, { 88200, 10 }, { 96000, 11 }, { 176400, 12 }, { 192000, 13 },
};
/* bclk (Hz) -> índice tabla PLL (start_up): HECHO */
static const int fs19xx_bclks[] = {
	256000, 512000, 1024000, 1024032, 1411200, 1536000,
	2048000, 2822400, 3072000, 6144000, 12288000,
};
/* TODO-1: HECHO — tabla en artifacts/audio/fs19xx-pll-table.txt
 * (`g_fs19xx_pll_tbl @rodata+0x1AD8` del .ko, 11 entradas; start_up usa
 * words[0..2] -> A1/A2/A3; 48 kHz/32 b -> idx 9: C000/005D/0260).
 * Falta: copiarla aquí como static const. words[3..5] sin uso conocido. */

/* Entrada de tabla de preset: descriptor (ver fsm_reg_update_bits @0x3348) */
struct fs19xx_regent {
	u16 desc;	/* bits15:12 ancho-1, bits11:8 shift, bits7:0 addr */
	u16 val;
};
/* Escena: máscara + lista (ver fsm_write_reg_tbl @0x479c, tipo 3) */
struct fs19xx_scene_ent {
	u16 mask; u16 desc; u16 val;
};

/* TODO-2: generar con `fsm-blob-parser.py --emit-c` (aún no implementado):
 *  - fs19xx_common[51]   (tipo 2 del slice; idéntica en los 4 salvo idx 24/25)
 *  - fs19xx_scenes[10][15] por amp (máscaras 0x1..0x40 comunes + 2 propias)
 *  Ver fsm-blob-decoded-full.txt (842 líneas, ya volcado).
 *  Diferencias idx24/25 entre amps: reg 0x1A (0x33/0x11/0x22/0x00) y 0x1C
 *  (0x4C4E/0x4446/0x48CA/0x4072): calibración por esquina, NO promediar. */

/* Secuencias (HECHO por decompilado; ver ADD2 §2):
 * probe:   vddd on -> reset low/10ms/high/1ms -> DEVID[0x03] -> fw/tablas ->
 *          reg_init (reset-danza + poll 0x0E + común + escena) [fsm_probe @0x5b64,
 *          fs19xx_reg_init @0x6304]
 * enable:  switch_preset (escena) + start_up (i2s+pll+0x11=0xEF+vol+0x30=0x210)
 *          [fsm_speaker_onn @0x5694, fs19xx_start_up @0x65e8]
 * disable: 0x30=0x310, 0x10=1, 35ms, 0x11=0 [fs19xx_shut_down @0x6b3c]
 * volumen: reg 0x16 = (vol<<8)|0xC0 [fsm_config_vol @0x4bf0]
 * mute:    playback mute=0 -> speaker_onn, mute=1 -> speaker_off
 *          [fsm_mute_stream @0x6dc8]
 */

/* DAI vendor (HECHO por relocs del .ko):
 *  nombre "fs16xx-aif", streams "AIF Playback"/"AIF Capture",
 *  formats S16_LE|S24_LE|S32_LE|S24_3LE (0x100000444),
 *  rates 8000/16000/32000/44100/48000/96000 (constraint_list, count=6),
 *  ops: set_sysclk, set_fmt, startup, shutdown, hw_params, mute_stream.
 *  TODO-3: ch_min/ch_max (crudo 1..4 INFERIDO, §3.3 del informe).
 *  TODO-4: codec ops = {probe, remove} + 7 kcontrols SOC_SINGLE_EXT
 *  (FSM_Scene/Volume/Stop/AMP_ON/Rotation/Ultrasound_Enable/SW_GPIO).
 */

/* DT (nuevo binding; compatible vendor "foursemi,fs16xx"):
 *  TODO-5: "interrupts" (el vendor pide `interrupts` pero el DT trae
 *  `irq-gpio` -> IRQ sin cablear; en mainline cablear bien o replicar polling).
 *  TODO-6: reset-gpio (FS19XX_RST_%02X), fsm_vddd (regulator), spksw-gpio (op).
 *  TODO-7: decidir "fsm,re25-dft" vs info[2] del preset (0x102): el vendor
 *  IGNORA el DT (init_info sobreescribe con el preset). Propuesta: usar preset.
 */
