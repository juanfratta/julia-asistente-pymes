// Evalúa la recuperación sola, sin el modelo de lenguaje: para cada consulta busca en Supabase
// y mide si aparece la sección esperada, en qué posición y con qué similitud.
// Sirve para calibrar k y el umbral antes de tocar el prompt.
// Uso:  node rag/evaluar_rag.mjs [k=4]
// Variables: GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { embeber, supabase, vectorTexto, entorno } from "./comun.mjs";

const aqui = dirname(fileURLToPath(import.meta.url));
const k = Number(process.argv[2] ?? 4);
const env = entorno("GEMINI_API_KEY", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY");
const db = supabase(env.SUPABASE_URL, env.SUPABASE_SERVICE_ROLE_KEY);
const { consultas } = JSON.parse(readFileSync(join(aqui, "consultas_rag.json"), "utf8"));

const vectores = await embeber(consultas.map((c) => c.consulta), "RETRIEVAL_QUERY", env.GEMINI_API_KEY);
const filas = [];
for (const [i, c] of consultas.entries()) {
  const t0 = Date.now();
  const res = await db.rpc("buscar_kb", { consulta: vectorTexto(vectores[i]), k });
  const ms = Date.now() - t0;
  const claves = res.map((r) => `${r.doc_id}::${r.seccion}`);
  const pos = claves.findIndex((x) => c.esperado.includes(x));
  filas.push({
    id: c.id, tipo: c.tipo, consulta: c.consulta,
    top1: claves[0], sim_top1: res[0]?.similitud ?? 0,
    sim_esperada: pos >= 0 ? res[pos].similitud : null,
    posicion: pos >= 0 ? pos + 1 : null, ms,
  });
}

const pos = filas.filter((f) => f.tipo === "positiva");
const neg = filas.filter((f) => f.tipo === "negativa");
const hit1 = pos.filter((f) => f.posicion === 1).length / pos.length;
const hitk = pos.filter((f) => f.posicion).length / pos.length;
const mrr = pos.reduce((s, f) => s + (f.posicion ? 1 / f.posicion : 0), 0) / pos.length;

// Umbral: probamos valores y contamos cuántas positivas pasan (su sección esperada supera el umbral)
// y cuántas negativas quedan afuera (su mejor similitud queda por debajo).
const umbrales = [];
for (let u = 0.4; u <= 0.8001; u += 0.025) {
  const posOk = pos.filter((f) => f.sim_esperada !== null && f.sim_esperada >= u).length;
  const negOk = neg.filter((f) => f.sim_top1 < u).length;
  umbrales.push({ umbral: +u.toFixed(3), positivas_ok: posOk, negativas_ok: negOk, total_ok: posOk + negOk });
}
const mejor = umbrales.reduce((a, b) => (b.total_ok > a.total_ok ? b : a));

const r3 = (x) => (x === null ? "—" : x.toFixed(3));
let md = `# Evaluación de la recuperación (k=${k}, ${new Date().toISOString()})\n\n`;
md += `Positivas: ${pos.length} · hit@1 ${(hit1 * 100).toFixed(0)} % · hit@${k} ${(hitk * 100).toFixed(0)} % · MRR ${mrr.toFixed(3)}\n\n`;
md += `| id | consulta | primer resultado | sim. 1.º | sim. esperada | posición | ms |\n|---|---|---|---|---|---|---|\n`;
for (const f of filas) md += `| ${f.id} | ${f.consulta} | ${f.top1} | ${r3(f.sim_top1)} | ${r3(f.sim_esperada)} | ${f.posicion ?? "—"} | ${f.ms} |\n`;
md += `\n## Barrido de umbral\n\n| umbral | positivas que pasan (de ${pos.length}) | negativas que quedan afuera (de ${neg.length}) | total |\n|---|---|---|---|\n`;
for (const u of umbrales) md += `| ${u.umbral} | ${u.positivas_ok} | ${u.negativas_ok} | ${u.total_ok} |\n`;
md += `\nMejor umbral en este conjunto: ${mejor.umbral} (${mejor.total_ok} de ${filas.length}). Ojo: con 34 consultas es una referencia, no un valor definitivo.\n`;

mkdirSync(join(aqui, "resultados"), { recursive: true });
const sello = new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-");
writeFileSync(join(aqui, "resultados", `rag_k${k}_${sello}.json`), JSON.stringify({ k, hit1, hitk, mrr, mejor, umbrales, filas }, null, 2));
writeFileSync(join(aqui, "resultados", `rag_k${k}_${sello}.md`), md);
console.log(md);
