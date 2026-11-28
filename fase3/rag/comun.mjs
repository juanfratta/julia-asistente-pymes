// Funciones compartidas por indexar.mjs y evaluar_rag.mjs. Node 18 o más nuevo, sin dependencias.
import { readFileSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";

export const MODELO_EMB = "gemini-embedding-001";
export const DIMENSIONES = 768;
const GEMINI = "https://generativelanguage.googleapis.com/v1beta";

export function entorno(...nombres) {
  const faltan = nombres.filter((n) => !process.env[n]);
  if (faltan.length) {
    console.error(`Faltan variables de entorno: ${faltan.join(", ")}`);
    process.exit(1);
  }
  return Object.fromEntries(nombres.map((n) => [n, process.env[n]]));
}

// ---------- Chunking estructural: un fragmento por sección "## " ----------
// Cada fragmento lleva adelante el título del documento y el de la sección, para que el
// embedding y el modelo sepan de qué habla aunque se lea solo.
export function leerBase(dir) {
  const archivos = readdirSync(dir).filter((f) => f.endsWith(".md") && !f.startsWith("PENDIENTES"));
  const chunks = [];
  for (const archivo of archivos.sort()) {
    const crudo = readFileSync(join(dir, archivo), "utf8");
    const m = crudo.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
    if (!m) throw new Error(`${archivo}: falta el encabezado con id, titulo y version`);
    const meta = Object.fromEntries(
      m[1].split("\n").map((l) => l.split(/:\s(.+)/)).filter((p) => p.length > 1).map(([k, v]) => [k.trim(), v.trim()])
    );
    const cuerpo = m[2].replace(/^# .*\n/m, "");
    const partes = cuerpo.split(/^## /m);
    const intro = partes.shift().trim();
    if (intro) partes.unshift(`Sobre este documento\n${intro}`);
    for (const parte of partes) {
      const [titulo, ...resto] = parte.split("\n");
      const texto = resto.join("\n").trim();
      if (!texto) continue;
      const contenido = `${meta.titulo} — ${titulo.trim()}\n\n${texto}`;
      chunks.push({
        doc_id: meta.id,
        doc_titulo: meta.titulo,
        seccion: titulo.trim(),
        contenido,
        tokens_aprox: Math.ceil(contenido.length / 3.5),
        version: meta.version,
        hash: createHash("sha256").update(contenido).digest("hex").slice(0, 16),
      });
    }
  }
  return chunks;
}

// ---------- Embeddings de Gemini ----------
function normalizar(v) {
  const n = Math.hypot(...v);
  return v.map((x) => x / n);
}

async function pedir(url, opciones, intentos = 4) {
  for (let i = 0; i < intentos; i++) {
    const r = await fetch(url, opciones);
    if (r.ok) return r.json();
    if (r.status === 429 || r.status >= 500) {
      await new Promise((ok) => setTimeout(ok, 2000 * (i + 1)));
      continue;
    }
    throw new Error(`${r.status} ${await r.text()}`);
  }
  throw new Error(`Sin respuesta después de ${intentos} intentos: ${url}`);
}

// tipo: "RETRIEVAL_DOCUMENT" para indexar, "RETRIEVAL_QUERY" para buscar.
export async function embeber(textos, tipo, apiKey, titulos = []) {
  const salida = [];
  for (let i = 0; i < textos.length; i += 50) {
    const lote = textos.slice(i, i + 50).map((t, j) => ({
      model: `models/${MODELO_EMB}`,
      content: { parts: [{ text: t }] },
      taskType: tipo,
      outputDimensionality: DIMENSIONES,
      ...(tipo === "RETRIEVAL_DOCUMENT" && titulos[i + j] ? { title: titulos[i + j] } : {}),
    }));
    const r = await pedir(`${GEMINI}/models/${MODELO_EMB}:batchEmbedContents`, {
      method: "POST",
      headers: { "content-type": "application/json", "x-goog-api-key": apiKey },
      body: JSON.stringify({ requests: lote }),
    });
    salida.push(...r.embeddings.map((e) => normalizar(e.values)));
  }
  return salida;
}

// ---------- Supabase (PostgREST) ----------
export function supabase(url, clave) {
  const h = { apikey: clave, authorization: `Bearer ${clave}`, "content-type": "application/json" };
  return {
    get: (ruta) => pedir(`${url}/rest/v1/${ruta}`, { headers: h }),
    upsert: (tabla, filas, conflicto) =>
      fetch(`${url}/rest/v1/${tabla}?on_conflict=${conflicto}`, {
        method: "POST",
        headers: { ...h, prefer: "resolution=merge-duplicates,return=minimal" },
        body: JSON.stringify(filas),
      }).then(async (r) => { if (!r.ok) throw new Error(`${r.status} ${await r.text()}`); }),
    borrar: (ruta) =>
      fetch(`${url}/rest/v1/${ruta}`, { method: "DELETE", headers: h }).then(async (r) => {
        if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
      }),
    rpc: (fn, args) => pedir(`${url}/rest/v1/rpc/${fn}`, { method: "POST", headers: h, body: JSON.stringify(args) }),
  };
}

export const vectorTexto = (v) => `[${v.map((x) => x.toFixed(7)).join(",")}]`;
