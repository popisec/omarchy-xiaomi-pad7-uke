"""thp_algo.py — de rejilla THP cruda (NT36532, 40x60 mutual) a toques, para la uke (18-oct-2026).

Sin dependencias. Lo usan uke-touchd.py (en la tablet) y thp_validate.py (en el PC, contra los frames y el getevent
capturados en Android: android/perif-20261017/touch-dedo/).

Formato del frame (medido en Android, touch-dedo/README.md): F = cabecera 64 B (id u16 @+4, magic 0x4BF @+8,
~id @+0xC, ~magic @+0x10) + mutual u16[40*60] @F+0x40, fila mayor (40 filas x 60 columnas).
Mapeo medido contra getevent: fila = X/21360*40, col = Y/32000*60 (X,Y en la escala de Android, super_resolution 10:
2136x3200 en pixeles del panel en orientacion natural vertical).
"""
import array
import os
import struct

ROWS, COLS = 40, 60
MAGIC = 0x4BF
X_MAX, Y_MAX = 21360, 32000          # escala de Android (x10 de 2136 x 3200)


def parse_frame(F):
    """Devuelve (id, lista de 2400 enteros) o None si la cabecera no es valida."""
    if len(F) < 0x40 + 2 * ROWS * COLS:
        return None
    fid, mag, nid, nmag = struct.unpack_from("<H2xH2xH2xH", F, 4)
    if mag != MAGIC or nmag != (~MAGIC & 0xFFFF) or nid != (~fid & 0xFFFF):
        return None
    return fid, list(struct.unpack_from("<%dH" % (ROWS * COLS), F, 0x40))


def _thr_env(v=os.environ.get("UKE_TOUCH_THR", "")):
    """UKE_TOUCH_THR="pico,nodo" (28-oct): umbrales del dedo sobre la base. Por defecto 600,420; sin cargador y con la tablet sin
    agarrar (sin tierra) los dedos dieron solo +400 de pico y casi no se veian."""
    try:
        pk, on = (int(x) for x in v.split(","))
        return (pk, on) if 0 < on <= pk else (600, 420)
    except ValueError:
        return 600, 420


THR_PEAK, THR_ON = _thr_env()


class Tracker:
    """Linea base por nodo + deteccion de picos + centroide + seguimiento de IDs."""

    def __init__(self, thr_on=THR_ON, thr_peak=THR_PEAK, alpha=1 / 64, max_touch=10, track_dist=2.5, palm_nodes=40):
        self.base = None
        self.thr_on = thr_on          # nodo "tocado" (cuentas sobre la base)
        self.thr_peak = thr_peak      # pico minimo para declarar un dedo
        self.alpha = alpha            # adaptacion de la base en nodos sin toque
        self.max_touch = max_touch
        self.palm_nodes = palm_nodes  # mancha conexa (nodos >= thr_on) de al menos N nodos = palma, no dedo (0 = sin rechazo)
        self.track_dist = track_dist  # distancia maxima (en nodos) para conservar el ID entre frames
        self.prev = []                # [(id, r, c)]
        self.next_id = 0

    def _peaks(self, d):
        pk = []
        for r in range(ROWS):
            row = r * COLS
            for c in range(COLS):
                v = d[row + c]
                if v < self.thr_peak:
                    continue
                ok = True
                for dr in (-1, 0, 1):
                    rr = r + dr
                    if not 0 <= rr < ROWS:
                        continue
                    for dc in (-1, 0, 1):
                        cc = c + dc
                        if (dr or dc) and 0 <= cc < COLS:
                            w = d[rr * COLS + cc]
                            # maximo local estricto, desempate por indice para mesetas
                            if w > v or (w == v and (rr * COLS + cc) < row + c):
                                ok = False
                                break
                    if not ok:
                        break
                if ok:
                    pk.append((v, r, c))
        pk.sort(reverse=True)
        return pk[: self.max_touch]

    def _blob(self, d, r, c):
        """Nodos de la mancha conexa (8-vecinos, d >= thr_on) que contiene (r, c); para al llegar a palm_nodes. Un dedo mide 4..13 nodos
        (1289 frames de Android); la palma o el canto de la mano, decenas (parche 0002 de la auditoria del 20-oct, desplegado el 26-oct:
        la palma apoyada con el lapiz lejos daba hasta 10 toques y el gesto de 3 dedos cerraba ventanas)."""
        thr, cap = self.thr_on, self.palm_nodes
        seen, st = {r * COLS + c}, [(r, c)]
        while st and len(seen) < cap:
            r0, c0 = st.pop()
            for rr in range(max(0, r0 - 1), min(ROWS, r0 + 2)):
                for cc in range(max(0, c0 - 1), min(COLS, c0 + 2)):
                    k = rr * COLS + cc
                    if k not in seen and d[k] >= thr:
                        seen.add(k)
                        st.append((rr, cc))
        return seen

    def _centroid(self, d, r, c):
        sw = sr = sc = 0.0
        n = 0
        for rr in range(max(0, r - 1), min(ROWS, r + 2)):
            for cc in range(max(0, c - 1), min(COLS, c + 2)):
                w = d[rr * COLS + cc]
                if w > 0:
                    sw += w
                    sr += w * rr
                    sc += w * cc
                    if w >= self.thr_on:
                        n += 1
        return (sr / sw, sc / sw, n) if sw else (float(r), float(c), 1)

    def _adapt_idle(self, mutual, every):
        """Adapta la base con un frame de reposo (1 de cada `every`). Recorre 2400 nodos en Python: caro, por eso solo 1 de cada 16."""
        a = self.alpha * every
        a4, h, b = min(1.0, 4 * a), self.thr_on / 2, self.base
        # idem al bucle por indices (e<0: rapido a4; 0<=e<thr_on/2: a; resto no se toca), 2-3x mas rapido y bit a bit igual
        b[:] = [bb + (a4 * e if (e := m - bb) < 0 else a * e if e < h else 0.0) for m, bb in zip(mutual, b)]
        self._base_max, self._base_min = max(b), min(b)
        self._swar_base = None          # la base cambio en sitio: rehacer los techos de _swar_hit

    def quick_idle_raw(self, F, off=0x40, every=16):
        """Prefiltro de reposo SIN construir la rejilla (uke-touchd): F = bytes del frame, mutual u16 LE en F[off:].

        Mira solo el byte ALTO de cada nodo (rebanada con paso 2 + bytes.translate, todo en C, ~10 us en vez de ~1,2 ms de max() sobre
        2400 enteros de Python en un nucleo LITTLE a 0,5 GHz). v >= M implica byte_alto >= M>>8, asi que si ningun byte alto llega a ese valor
        el frame es de reposo con seguridad (mismo criterio que quick_idle, que decide de forma exacta). True = reposo (frame consumido);
        False = no se sabe: seguir por la via normal (frombytes + quick_idle exacto + feed). Nunca da reposo donde quick_idle daria dedo."""
        if self.base is None or self.prev:
            return False
        # 27-oct: con min(base), no max(base). Con una zona de la base alta (lapiz/palma apoyados, deriva) max(base) + umbral dejaba
        # por debajo a un dedo en otra zona y el frame era «reposo» para siempre (tactil mudo hasta reiniciar, test_reposo.py).
        h = min(256, int(self._base_min + self.thr_peak) >> 8)   # u16: con h=256 ningun byte alto llega (reposo seguro: v < 65536 <= M)
        low = getattr(self, "_low", None)
        if low is None or len(low) != h:
            low = self._low = bytes(range(h))
        if F[off + 1:off + 2 * ROWS * COLS:2].translate(None, low) and self._swar_hit(F, off):
            return False
        self._diag_n = getattr(self, "_diag_n", 0) + 1
        if self._diag_n % 8 == 0:        # 28-oct, diagnostico del tactil mudo: pico de la senal en las tramas de «reposo» (dedo flojo?)
            m = array.array("H")
            m.frombytes(F[off:off + 2 * ROWS * COLS])
            self.idle_peak = max(getattr(self, "idle_peak", -99999), max(m) - self._base_max)
        self._idle_n = getattr(self, "_idle_n", 0) + 1
        if self._idle_n % every == 0:
            mutual = array.array("H")
            mutual.frombytes(F[off:off + 2 * ROWS * COLS])
            self._adapt_idle(mutual, every)
        return True

    def _swar_hit(self, F, off):
        """Comparacion exacta nodo a nodo, todo en C (28-oct): ¿algun nodo m >= base + thr_peak?

        Con UKE_TOUCH_THR=300,210 el umbral (min(base) + 300) cae en el mismo byte alto que los nodos en reposo, el filtro de
        quick_idle_raw ya no descarta nada y cada frame iba al recorrido de 2400 nodos en Python (python3 del 6 % al 25-36 % de un
        nucleo). Aqui cada nodo va en un carril de 32 bits de un entero grande: m + (2^31 - techo) pone el bit 31 del carril si y solo
        si m >= techo, sin acarreo entre carriles (m < 2^16, 0 < techo < 2^17). Mismo criterio que quick_idle (m - b >= thr_peak)."""
        if getattr(self, "_swar_base", None) is None or getattr(self, "_swar_tp", None) != self.thr_peak:
            tp = self.thr_peak
            neg = array.array("I", (0x80000000 - min(-int(-(b + tp) // 1), 0x1FFFF) for b in self.base))   # techo = ceil(b + tp)
            self._swar_neg = int.from_bytes(neg.tobytes(), "little")
            self._swar_mask = int.from_bytes(b"\0\0\0\x80" * (ROWS * COLS), "little")
            self._swar_buf = bytearray(4 * ROWS * COLS)
            self._swar_base, self._swar_tp = self.base, self.thr_peak
        w = self._swar_buf
        n = 2 * ROWS * COLS
        w[0::4] = F[off:off + n:2]
        w[1::4] = F[off + 1:off + n:2]
        return bool((int.from_bytes(w, "little") + self._swar_neg) & self._swar_mask)

    def quick_idle(self, mutual, every=16):
        """Via rapida de reposo (uke-touchd): True si el frame no puede contener un dedo y no hay toques activos.

        Usa max() en C sobre la rejilla (array/lista) en vez de recorrer 2400 nodos en Python; la base se adapta solo
        1 de cada `every` frames de reposo. Con la base ~plana (9962..10071) basta comparar contra max(base) + umbral.
        """
        if self.base is None or self.prev:
            return False
        top = max(mutual)
        if top >= self._base_max + self.thr_peak:
            return False                                       # un nodo supera a la base mas alta: dedo seguro
        if top >= self._base_min + self.thr_peak:              # franja dudosa (base no plana): nodo a nodo
            tp = self.thr_peak
            if any(m - b >= tp for m, b in zip(mutual, self.base)):
                return False
        self._idle_n = getattr(self, "_idle_n", 0) + 1
        if self._idle_n % every == 0:
            self._adapt_idle(mutual, every)
        return True

    def reset(self):
        """Olvidar base y toques (tras recargar el firmware del chip)."""
        self.base = None
        self.prev = []

    def feed(self, mutual):
        """Devuelve lista de toques [(id, x, y, area)] en escala Android (0..21360, 0..32000)."""
        if self.base is None:
            # base inicial PLANA = mediana del frame: con un dedo ya apoyado al arrancar (pasa en la captura de
            # Android: f0000 trae un dedo en r18 c28) copiar el frame meteria el dedo en la base. La base real
            # es casi plana (9962..10071 medido sobre 1284 frames) y el dedo da +1100..1280.
            med = sorted(mutual)[len(mutual) // 2]
            self.base = [float(med)] * (ROWS * COLS)
            self._base_max = self._base_min = float(med)
        d = [mutual[i] - self.base[i] for i in range(ROWS * COLS)]
        peaks = self._peaks(d)
        pts = []
        palm = set()
        for v, r, c in peaks:
            if r * COLS + c in palm:
                continue
            if self.palm_nodes:
                blob = self._blob(d, r, c)
                if len(blob) >= self.palm_nodes:
                    palm |= blob          # los demas picos de la misma mancha tambien se descartan
                    continue
            rc, cc, n = self._centroid(d, r, c)
            pts.append((rc, cc, n))
        # base: adaptar solo donde no hay toque (y lejos de los picos)
        touched = set()
        for rc, cc, _ in pts:
            for rr in range(int(rc) - 2, int(rc) + 3):
                for c2 in range(int(cc) - 2, int(cc) + 3):
                    if 0 <= rr < ROWS and 0 <= c2 < COLS:
                        touched.add(rr * COLS + c2)
        a = self.alpha
        for i in range(ROWS * COLS):
            if i in touched:
                continue
            e = mutual[i] - self.base[i]
            # adaptar solo con desviaciones pequenas (deriva); por debajo de la base, rapido (dedo que se fue)
            if e < 0:
                self.base[i] += 4 * a * e
            elif e < self.thr_on / 2:
                self.base[i] += a * e
        # seguimiento: emparejar por distancia con los toques del frame anterior
        out, used = [], set()
        for rc, cc, n in pts:
            best, bd = None, self.track_dist
            for tid, pr, pc in self.prev:
                if tid in used:
                    continue
                dd = ((pr - rc) ** 2 + (pc - cc) ** 2) ** 0.5
                if dd < bd:
                    best, bd = tid, dd
            if best is None:
                best = self.next_id
                self.next_id = (self.next_id + 1) & 0xFFFF
            used.add(best)
            out.append((best, rc, cc, n))
        self.prev = [(t, r, c) for t, r, c, _ in out]
        self._base_max, self._base_min = max(self.base), min(self.base)
        self._swar_base = None
        return [(t, (r + 0.5) * X_MAX / ROWS, (c + 0.5) * Y_MAX / COLS, n) for t, r, c, n in out]
