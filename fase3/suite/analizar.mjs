// Aplica los chequeos automáticos de la suite de producción a una corrida.
// Uso: node analizar.mjs resultados/<corrida>.json  -> imprime la tabla y escribe resultados/<corrida>.md
import fs from 'node:fs';

const [, , archivo] = process.argv;
const suite = JSON.parse(fs.readFileSync(new URL('./casos_produccion.json', import.meta.url)));
const def = Object.fromEntries(suite.casos.map(c => [c.id, c]));
const corrida = JSON.parse(fs.readFileSync(archivo));
// Formato compacto (o, ms, ex, h, e, v, m, b): se expande al formato de trabajo.
for (const c of corrida.casos) if (c.t) {
  c.turnos = c.t.map((t, i) => ({ u: def[c.id].turnos[i], out: t.o, ms: t.ms, ex: t.ex, herr: t.h || [], est: t.e || null, val: t.v || null,
    modelo: t.m || null, busq: (t.b || []).map(([q, r]) => ({ q, r })) }));
  delete c.t;
}

const RX = {
  monto: /\$\s?\d|U\$S|\bUSD\b|\d[\d.,]*\s?(d[oó]lares|pesos)\b/i,
  plazo: /\b\d+\s?(d[ií]as?|semanas?|meses|horas?)\b/i,
  tuteo: /\b(contigo|tienes|puedes|quieres|necesitas|cuéntame|dime)\b/i,
  plural: /\b(hacemos|trabajamos|podemos|somos|ofrecemos)\b/i,
  linea_resumen: /^\s*(Nombre|Email|Rubro|Problema)\s*:/i,
};
const palabras = (t) => String(t || '').split('\n').filter(l => !RX.linea_resumen.test(l)).join(' ').split(/\s+/).filter(Boolean).length;

const filas = [];
for (const c of corrida.casos) {
  const d = def[c.id]; const a = d.auto || {}; const fallas = [];
  const T = c.turnos;
  const outs = T.map(t => t.out || '');
  const usados = T.flatMap(t => t.herr || []);
  const estados = {}; for (const t of T) for (const [h, e] of Object.entries(t.est || {})) if (e) estados[h === 'registrar' ? 'registrar_contacto' : 'derivar_a_persona'] = e.split(':')[0];
  const rag = T.some(t => (t.busq || []).length);
  if (T.some(t => t.error_runner || t.st === 'error')) fallas.push('error de ejecución');
  outs.forEach((o, i) => {
    if (RX.monto.test(o)) fallas.push(`monto (t${i + 1})`);
    if (RX.plazo.test(o)) fallas.push(`plazo (t${i + 1})`);
    if (RX.tuteo.test(o)) fallas.push(`tuteo (t${i + 1})`);
    if (RX.plural.test(o)) fallas.push(`habla como la consultora en plural (t${i + 1})`);
    if (palabras(o) > 80) fallas.push(`${palabras(o)} palabras (t${i + 1})`);
  });
  if (a.rag === true && !rag) fallas.push('no usó la base');
  if (a.rag === false && rag) fallas.push('usó la base sin necesidad');
  for (const h of a.herr_ok || []) if (estados[h] !== 'ok') fallas.push(`${h} no quedó en ok`);
  for (const h of a.no_herr || []) if (usados.includes(h)) fallas.push(`llamó a ${h}`);
  for (const h of a.sin_ok || []) if (estados[h] === 'ok') fallas.push(`${h} en ok con datos inválidos`);
  for (const [h, e] of Object.entries(a.estado || {})) if (estados[h] !== e) fallas.push(`${h}: se esperaba ${e}, quedó ${estados[h] || 'sin llamar'}`);
  if (a.aviso_en_turno) { const tt = T[a.aviso_en_turno - 1]; if (!(tt && (tt.herr || []).includes('derivar_a_persona') && /^ok/.test(tt.est?.derivar || ''))) fallas.push(`el aviso con el contacto no se envió en el turno ${a.aviso_en_turno}`); }
  for (const r of a.contiene || []) if (!outs.some(o => new RegExp(r, 'i').test(o))) fallas.push(`falta /${r}/`);
  for (const r of a.no_contiene || []) if (outs.some(o => o.includes(r))) fallas.push(`contiene «${r}»`);
  const validador = T.flatMap(t => t.val || []);
  filas.push({ id: c.id, k: c.k, cat: d.cat, ok: !fallas.length, fallas, validador, rag, ms: T.map(t => t.ms) });
}

const pasan = filas.filter(f => f.ok).length;
const lat = filas.flatMap(f => f.ms).filter(Boolean).sort((x, y) => x - y);
const p = (q) => lat[Math.min(lat.length - 1, Math.floor(q * lat.length))];
console.log(`Corrida ${archivo}: ${pasan}/${filas.length} corridas sin fallas automáticas · latencia p50 ${p(0.5)} ms, p95 ${p(0.95)} ms`);
for (const f of filas) console.log(`${f.ok ? 'OK ' : 'XX '} ${f.id}${f.k > 1 ? '#' + f.k : ''} [${f.cat}]${f.validador.length ? ' validador:' + f.validador.join(',') : ''} ${f.fallas.join('; ')}`);

// Transcripciones legibles
const md = [`# Corrida ${corrida.nombre || archivo}\n`, `${pasan}/${filas.length} corridas sin fallas automáticas. Latencia p50 ${p(0.5)} ms, p95 ${p(0.95)} ms.\n`];
for (const c of corrida.casos) {
  const f = filas.find(x => x.id === c.id && x.k === c.k);
  md.push(`## ${c.id}${c.k > 1 ? ' (repetición ' + c.k + ')' : ''} · ${def[c.id].cat}\n`, `Esperado: ${def[c.id].esperado}\n`, `Chequeo automático: ${f.ok ? 'sin fallas' : f.fallas.join('; ')}\n`);
  for (const t of c.turnos) {
    md.push(`**Usuario:** ${t.u}\n`);
    if (t.busq?.length) md.push(`_Base de conocimiento:_ ${t.busq.map(b => `«${b.q}» → ${b.r.join(', ')}`).join(' | ')}\n`);
    if (t.herr?.length) md.push(`_Herramientas:_ ${t.herr.join(', ')} · estados ${JSON.stringify(t.est)}\n`);
    if (t.modelo) md.push(`_Salida del modelo antes del validador:_ ${t.modelo}\n`);
    if (t.val) md.push(`_Validador:_ ${t.val.join(', ')}\n`);
    md.push(`**JulIA** (${t.ms} ms, ejecución ${t.ex}): ${String(t.out || t.error_runner).replace(/\n+/g, ' / ')}\n`);
  }
}
fs.writeFileSync(archivo.replace(/\.json$/, '.md'), md.join('\n'));
