import json, base64, os, re, glob
R = os.path.expanduser('~/proyectos/otro-proyecto/omarchy-uke/docs/planes/koi-ab')
ab = {e['id']: e for e in json.load(open(R + '/ab.json'))['elementos']}
ORDEN = ['hundimiento', 'var-asagi', 'var-bekko', 'agua-dia', 'agua-tarde', 'agua-noche', 'loto', 'luna', 'luna-fases', 'rana', 'rana-croa',
         'hielo-copos', 'niebla', 'fugaz', 'fantasma', 'farolillos', 'fuegos']
EXTRA = {'agua-dia': [('agua-tira.png', 'Cómo se mueve el agua, paso a paso'), ('agua-con-peces.png', 'Las tres aguas con peces encima')],
         'luna': [('luna-con-koi.png', 'La luna iluminando a un koi y un nenúfar')],
         'farolillos': [('luz-con-koi.png', 'Un koi y un nenúfar junto a un farolillo')]}
def uri(p): return 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()
datos, faltan = [], []
for i in ORDEN:
    jp = R + '/c/%s.json' % i
    if not os.path.exists(jp) or not os.path.exists(R + '/c/%s-c.png' % i): faltan.append(i); continue
    j = json.load(open(jp)); a = ab[i]
    ops = [('A', 'original', uri(R + '/' + a['a'])), ('B', 'revisión', uri(R + '/' + a['b'])), ('C', 'nueva', uri(R + '/c/%s-c.png' % i))]
    if os.path.exists(R + '/c/%s-c2.png' % i): ops.append(('C2', 'otra idea', uri(R + '/c/%s-c2.png' % i)))
    extras = []
    t = R + '/c/%s-tira.png' % i
    if os.path.exists(t): extras.append({'src': uri(t), 'pie': 'Estados o fotogramas de la versión C'})
    for f, pie in EXTRA.get(i, []):
        if os.path.exists(R + '/c/' + f): extras.append({'src': uri(R + '/c/' + f), 'pie': pie})
    datos.append({'id': i, 'titulo': a['titulo'], 'ops': [{'k': k, 'et': et, 'src': s} for k, et, s in ops], 'extras': extras,
                  'cambio': j.get('cambio', ''), 'porque': j.get('porque', ''), 'riesgo': j.get('riesgo', ''), 'animacion': j.get('animacion', '')})
html = open(R + '/index.html').read()
css = re.search(r'<style>(.*?)</style>', html, re.S).group(1)
css += '''
.par.n3{grid-template-columns:repeat(3,1fr)} .par.n4{grid-template-columns:repeat(4,1fr)}
.op.c[aria-pressed="true"],.op.c2[aria-pressed="true"]{border-color:var(--hoja)}
.op.c[aria-pressed="true"] .et,.op.c2[aria-pressed="true"] .et{color:var(--hoja)}
.ficha[data-voto="c"],.ficha[data-voto="c2"]{border-color:var(--hoja)}
figure{margin:0;display:flex;flex-direction:column;gap:4px;overflow-x:auto} figure img{image-rendering:pixelated;max-width:100%;height:auto;border-radius:2px}
figcaption{color:var(--tenue);font-size:.85rem}
.nota{display:flex;gap:8px;align-items:flex-start;flex-direction:column} .nota label{color:var(--tenue);font-size:.85rem}
.nota input{width:100%;background:var(--fondo);color:var(--texto);border:1px solid var(--linea);border-radius:4px;padding:8px;font:inherit;font-size:.9rem}
@media (max-width:760px){.par.n3,.par.n4{grid-template-columns:1fr 1fr}}
'''
pagina = '''<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Estanque koi: A o B</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@500;700&family=Atkinson+Hyperlegible:wght@400;700&display=swap" rel="stylesheet">
<style>''' + css + '''</style></head><body><main>
<div class="intro"><h1>Estanque koi: ronda C</h1>
<p>Son los elementos que dejaste sin marcar. A es el original, B la revisión y C la versión nueva, hecha por un diseñador dedicado solo a ese elemento. Toca la que prefieras; si ninguna te vale, déjala sin marcar y escribe qué le falta.</p>
<p id="faltan"></p></div>
<div id="fichas" style="display:flex;flex-direction:column;gap:16px"></div>
<section id="resumen"><h2>Tus elecciones</h2><textarea id="texto" readonly aria-label="Resumen de elecciones"></textarea></section>
</main>
<div class="barra"><div><span id="cuenta"></span><span style="display:flex;gap:8px;flex-wrap:wrap">
<button class="sec" id="todoC" type="button">Marcar todo C</button><button class="sec" id="borrar" type="button">Borrar</button>
<button class="acc" id="copiar" type="button">Copiar elecciones</button></span></div></div>
<script>
const DATOS = __DATOS__, FALTAN = __FALTAN__, CLAVE = "koi-ronda-c";
let st = { v: {}, n: {} };
try { st = Object.assign(st, JSON.parse(localStorage.getItem(CLAVE) || "{}")); } catch (e) {}
function el(tag, attrs, hijos) { const n = document.createElement(tag); for (const k in attrs || {}) { if (k === "text") n.textContent = attrs[k]; else n.setAttribute(k, attrs[k]); } (hijos || []).forEach(h => n.appendChild(h)); return n; }
if (FALTAN.length) document.getElementById("faltan").textContent = "Aún en el horno: " + FALTAN.join(", ") + ".";
const cont = document.getElementById("fichas");
DATOS.forEach(e => {
  const par = el("div", { class: "par n" + e.ops.length });
  e.ops.forEach(o => {
    const k = o.k.toLowerCase();
    const b = el("button", { type: "button", class: "op " + k, "data-id": e.id, "data-lado": k, "aria-pressed": "false" }, [
      el("span", { class: "et" }, [el("span", { text: o.k }), el("small", { text: o.et })]),
      el("img", { src: o.src, alt: e.titulo + ", versión " + o.k, loading: "lazy" })]);
    b.addEventListener("click", () => { st.v[e.id] = st.v[e.id] === k ? undefined : k; guardar(); pintar(); });
    par.appendChild(b);
  });
  const dl = el("dl");
  [["C hace", e.cambio], ["Por qué", e.porque], ["Se mueve", e.animacion], ["Pega", e.riesgo]].forEach(([t, v]) => { if (v) { dl.appendChild(el("dt", { text: t })); dl.appendChild(el("dd", { text: v })); } });
  const hijos = [el("h3", { text: e.titulo }), par, dl];
  e.extras.forEach(x => hijos.push(el("figure", {}, [el("img", { src: x.src, alt: x.pie, loading: "lazy" }), el("figcaption", { text: x.pie })])));
  const inp = el("input", { type: "text", id: "nota-" + e.id, placeholder: "Opcional: qué cambiarías" });
  inp.value = st.n[e.id] || "";
  inp.addEventListener("input", () => { st.n[e.id] = inp.value; guardar(); pintar(true); });
  hijos.push(el("div", { class: "nota" }, [el("label", { for: "nota-" + e.id, text: "Nota para el diseñador" }), inp]));
  cont.appendChild(el("article", { class: "ficha", "data-ficha": e.id }, hijos));
});
function guardar() { try { localStorage.setItem(CLAVE, JSON.stringify(st)); } catch (e) {} }
function resumen() {
  const g = { a: [], b: [], c: [], c2: [], x: [] }, notas = [];
  DATOS.forEach(e => { (g[st.v[e.id] || "x"]).push(e.titulo); if (st.n[e.id]) notas.push(e.titulo + ": " + st.n[e.id]); });
  return "Ronda C del estanque koi\\nC: " + (g.c.join("; ") || "ninguna") + "\\nC2: " + (g.c2.join("; ") || "ninguna") + "\\nB: " + (g.b.join("; ") || "ninguna") + "\\nA: " + (g.a.join("; ") || "ninguna") + "\\nSin marcar (ninguna convence): " + (g.x.join("; ") || "ninguna") + (notas.length ? "\\nNotas:\\n- " + notas.join("\\n- ") : "");
}
function pintar(soloTexto) {
  if (!soloTexto) {
    document.querySelectorAll(".op").forEach(b => b.setAttribute("aria-pressed", String(st.v[b.dataset.id] === b.dataset.lado)));
    document.querySelectorAll("[data-ficha]").forEach(f => { const v = st.v[f.dataset.ficha]; if (v) f.setAttribute("data-voto", v); else f.removeAttribute("data-voto"); });
  }
  const n = DATOS.filter(e => st.v[e.id]).length;
  document.getElementById("cuenta").textContent = "Elegidas " + n + " de " + DATOS.length;
  document.getElementById("texto").value = resumen();
}
document.getElementById("todoC").addEventListener("click", () => { DATOS.forEach(e => st.v[e.id] = "c"); guardar(); pintar(); });
document.getElementById("borrar").addEventListener("click", () => { st = { v: {}, n: {} }; document.querySelectorAll(".nota input").forEach(i => i.value = ""); guardar(); pintar(); });
document.getElementById("copiar").addEventListener("click", ev => {
  const t = document.getElementById("texto"), btn = ev.currentTarget;
  const hecho = ok => { btn.textContent = ok ? "Copiado" : "Selecciona el texto de abajo"; setTimeout(() => btn.textContent = "Copiar elecciones", 2500); };
  try { navigator.clipboard.writeText(t.value).then(() => hecho(true), () => { t.focus(); t.select(); hecho(false); }); } catch (e) { t.focus(); t.select(); hecho(false); }
});
pintar();
</script></body></html>'''
out = '/tmp/claude-1000/s/227430561544/scratchpad/koi/pub2/index.html'
open(out, 'w').write(pagina.replace('__DATOS__', json.dumps(datos, ensure_ascii=False)).replace('__FALTAN__', json.dumps([ab[i]['titulo'] for i in faltan], ensure_ascii=False)))
print(len(datos), 'fichas; faltan', faltan, os.path.getsize(out))
