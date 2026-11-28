// Indexa la base de conocimiento en Supabase.
// Uso:  node rag/indexar.mjs            (indexa solo lo que cambió y borra secciones que ya no existen)
//       node rag/indexar.mjs --seco     (muestra los fragmentos sin llamar a ninguna API)
//       node rag/indexar.mjs --todo     (vuelve a embeber todo, por ejemplo al cambiar de modelo)
// Variables: GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
import { leerBase, embeber, supabase, vectorTexto, entorno, MODELO_EMB, DIMENSIONES } from "./comun.mjs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const dirKb = join(dirname(fileURLToPath(import.meta.url)), "..", "kb");
const seco = process.argv.includes("--seco");
const todo = process.argv.includes("--todo");

const chunks = leerBase(dirKb);
const tokens = chunks.map((c) => c.tokens_aprox);
console.log(`${chunks.length} fragmentos de ${new Set(chunks.map((c) => c.doc_id)).size} documentos`);
console.log(`tokens aprox.: total ${tokens.reduce((a, b) => a + b, 0)}, mín ${Math.min(...tokens)}, máx ${Math.max(...tokens)}, promedio ${Math.round(tokens.reduce((a, b) => a + b, 0) / tokens.length)}`);

if (seco) {
  for (const c of chunks) console.log(`  ${c.doc_id.padEnd(20)} ${String(c.tokens_aprox).padStart(4)}  ${c.seccion}`);
  process.exit(0);
}

const env = entorno("GEMINI_API_KEY", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY");
const db = supabase(env.SUPABASE_URL, env.SUPABASE_SERVICE_ROLE_KEY);

const existentes = await db.get("kb_chunks?select=id,doc_id,seccion,hash");
const clave = (c) => `${c.doc_id}::${c.seccion}`;
const hashPrevio = new Map(existentes.map((e) => [clave(e), e.hash]));
const pendientes = todo ? chunks : chunks.filter((c) => hashPrevio.get(clave(c)) !== c.hash);

if (pendientes.length) {
  console.log(`Embebiendo ${pendientes.length} fragmentos con ${MODELO_EMB} (${DIMENSIONES} dimensiones)…`);
  const vectores = await embeber(pendientes.map((c) => c.contenido), "RETRIEVAL_DOCUMENT", env.GEMINI_API_KEY,
    pendientes.map((c) => `${c.doc_titulo} — ${c.seccion}`));
  const filas = pendientes.map((c, i) => ({ ...c, embedding: vectorTexto(vectores[i]), indexado_en: new Date().toISOString() }));
  await db.upsert("kb_chunks", filas, "doc_id,seccion");
}

const vigentes = new Set(chunks.map(clave));
const sobrantes = existentes.filter((e) => !vigentes.has(clave(e)));
if (sobrantes.length) await db.borrar(`kb_chunks?id=in.(${sobrantes.map((s) => s.id).join(",")})`);

console.log(`Listo: ${pendientes.length} actualizados, ${chunks.length - pendientes.length} sin cambios, ${sobrantes.length} borrados.`);
