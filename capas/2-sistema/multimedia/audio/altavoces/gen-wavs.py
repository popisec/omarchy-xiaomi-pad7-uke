#!/usr/bin/env python3
"""gen-wavs.py DIR — WAVs de la prueba de altavoces (23-oct-2026), S16 48 kHz estereo:
  lr-1k-m18.wav   1 kHz -18 dBFS: 3 s solo IZQUIERDA, 1 s silencio, 3 s solo DERECHA (mapa canal -> esquina)
  rosa-m18-8s.wav ruido rosa -18 dBFS RMS, 8 s, igual en los dos canales (escalones de nivel)
  1k-m12-8s.wav   1 kHz -12 dBFS, 8 s, los dos canales (para medir dB con el movil)"""
import math, random, struct, sys, wave, os
R = 48000; D = sys.argv[1]; os.makedirs(D, exist_ok=True)
def w(name, frames):
    with wave.open(os.path.join(D, name), 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(R)
        f.writeframes(b''.join(struct.pack('<hh', max(-32767, min(32767, int(l * 32767))), max(-32767, min(32767, int(r * 32767)))) for l, r in frames))
def tone(sec, a, ch):  # ch: 'L','R','LR'; rampas de 20 ms
    n = int(sec * R); out = []
    for i in range(n):
        e = min(1, i / (0.02 * R), (n - i) / (0.02 * R)); s = a * e * math.sin(2 * math.pi * 1000 * i / R)
        out.append((s if 'L' in ch else 0, s if 'R' in ch else 0))
    return out
db = lambda x: 10 ** (x / 20)
w('lr-1k-m18.wav', tone(3, db(-18), 'L') + [(0, 0)] * R + tone(3, db(-18), 'R'))
w('1k-m12-8s.wav', tone(8, db(-12), 'LR'))
random.seed(1); b = [0.0] * 7; p = []
for i in range(8 * R):  # filtro de Paul Kellet
    x = random.uniform(-1, 1)
    b[0] = 0.99886*b[0] + x*0.0555179; b[1] = 0.99332*b[1] + x*0.0750759; b[2] = 0.96900*b[2] + x*0.1538520
    b[3] = 0.86650*b[3] + x*0.3104856; b[4] = 0.55000*b[4] + x*0.5329522; b[5] = -0.7616*b[5] - x*0.0168980
    p.append(sum(b[:6]) + b[6] + x*0.5362); b[6] = x*0.115926
rms = math.sqrt(sum(v*v for v in p) / len(p)); g = db(-18) / rms
n = len(p); p = [v * g * min(1, i / (0.05*R), (n-i) / (0.05*R)) for i, v in enumerate(p)]
print('rosa: pico %.1f dBFS' % (20*math.log10(max(abs(v) for v in p))))
w('rosa-m18-8s.wav', [(v, v) for v in p])
