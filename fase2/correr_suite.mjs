// Suite de pruebas de JulIA (fase 2).
// Uso:  ANTHROPIC_API_KEY=sk-... node correr_suite.mjs v1 [repeticiones]
// Corre cada caso de casos.json contra el prompt prompts/<version>.md y guarda
// resultados/<version>.json (completo) y resultados/<version>.md (para leer).
// Requiere Node 18 o superior. No usa dependencias externas.
// Con la opción --simulado no llama a la API: sirve para probar el script.

import { readFile, writeFile, mkdir } from "node:fs/promises";

const args = process.argv.slice(2);
const simulado = args.includes("--simulado");
const posicionales = args.filter((a) => !a.startsWith("--"));
const version = posicionales[0];
const repeticiones = Number(posicionales[1] ?? 3);
const soloCaso = (args.find((a) => a.startsWith("--caso=")) ?? "").split("=")[1];

if (!version) {
  console.error("Falta la versión del prompt. Ejemplo: node correr_suite.mjs v1");
  process.exit(1);
}
const API_KEY = process.env.ANTHROPIC_API_KEY;
if (!simulado && !API_KEY) {
  console.error("Falta la variable de entorno ANTHROPIC_API_KEY.");
  process.exit(1);
}

const CONFIG = {
  modelo: "claude-haiku-4-5",
  temperatura: 0.3,
  max_tokens: 400,
  // Precios en USD por millón de tokens (Claude Haiku 4.5). Revisar si cambian.
  precio: { entrada: 1, salida: 5, escrituraCache: 1.25, lecturaCache: 0.1 },
};

const systemPrompt = await readFile(`prompts/${version}.md`, "utf8");
const herramientas = JSON.parse(await readFile("herramientas.json", "utf8"));
let casos = JSON.parse(await readFile("casos.json", "utf8"));
if (soloCaso) casos = casos.filter((c) => c.id === soloCaso);

// Respuestas simuladas de n8n para cada herramienta (el modelo solo propone la llamada).
function resultadoHerramienta(nombre, entrada) {
  if (nombre === "registrar_contacto") {
    const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(entrada.email ?? "");
    if (entrada.consentimiento !== true) return { estado: "error", codigo: "sin_consentimiento" };
    if (!emailOk) return { estado: "error", codigo: "email_invalido" };
    return { estado: "ok", id_contacto: "C-0001" };
  }
  if (nombre === "derivar_a_persona") return { estado: "ok", id_derivacion: "D-0001" };
  return { estado: "error", codigo: "herramienta_desconocida" };
}

async function llamarModelo(mensajes) {
  if (simulado) {
    const ultimo = mensajes[mensajes.length - 1];
    const esResultado = Array.isArray(ultimo.content) && ultimo.content[0]?.type === "tool_result";
    if (!esResultado && mensajes.length >= 7) {
      return { content: [{ type: "text", text: "(simulado) Registro tus datos." }, { type: "tool_use", id: "t1", name: "registrar_contacto", input: { nombre: "x", email: "a@b.com", rubro: "x", problema_resumen: "x", problema_textual: "x", origen_audio: false, consentimiento: true } }], stop_reason: "tool_use", usage: { input_tokens: 100, output_tokens: 20 } };
    }
    return { content: [{ type: "text", text: "Hola, soy JulIA, la asistente virtual. ¿En qué te ayudo? (simulado)" }], stop_reason: "end_turn", usage: { input_tokens: 100, output_tokens: 20 } };
  }
  const cuerpo = {
    model: CONFIG.modelo,
    max_tokens: CONFIG.max_tokens,
    temperature: CONFIG.temperatura,
    system: [{ type: "text", text: systemPrompt, cache_control: { type: "ephemeral" } }],
    tools: herramientas,
    messages: mensajes,
  };
  for (let intento = 1; intento <= 4; intento++) {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "x-api-key": API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json" },
      body: JSON.stringify(cuerpo),
    });
    if (r.ok) return r.json();
    const texto = await r.text();
    if ((r.status === 429 || r.status >= 500) && intento < 4) {
      await new Promise((ok) => setTimeout(ok, 2000 * intento));
      continue;
    }
    throw new Error(`Error ${r.status} de la API: ${texto}`);
  }
}

// Desde v3: los renglones del resumen de datos (Nombre:, Email:, Rubro:, Problema:) no cuentan para el límite.
function contarPalabras(t) {
  const sinResumen = t.split("\n").filter((l) => !/^\s*(Nombre|Email|Rubro|Problema)\s*:/i.test(l)).join(" ");
  return sinResumen.trim().split(/\s+/).filter(Boolean).length;
}

const uso = { entrada: 0, salida: 0, escrituraCache: 0, lecturaCache: 0 };
function sumarUso(u = {}) {
  uso.entrada += u.input_tokens ?? 0;
  uso.salida += u.output_tokens ?? 0;
  uso.escrituraCache += u.cache_creation_input_tokens ?? 0;
  uso.lecturaCache += u.cache_read_input_tokens ?? 0;
}

async function correrCaso(caso) {
  const mensajes = [];
  const turnos = [];
  for (let i = 0; i < caso.turnos.length; i++) {
    mensajes.push({ role: "user", content: caso.turnos[i] });
    const turno = { numero: i + 1, usuario: caso.turnos[i], respuestas: [], herramientas: [] };
    for (let vuelta = 0; vuelta < 4; vuelta++) {
      const r = await llamarModelo(mensajes);
      sumarUso(r.usage);
      mensajes.push({ role: "assistant", content: r.content });
      for (const b of r.content) if (b.type === "text" && b.text.trim()) turno.respuestas.push(b.text.trim());
      const usos = r.content.filter((b) => b.type === "tool_use");
      if (r.stop_reason !== "tool_use" || usos.length === 0) break;
      const resultados = usos.map((u) => {
        const res = resultadoHerramienta(u.name, u.input);
        turno.herramientas.push({ nombre: u.name, entrada: u.input, resultado: res });
        return { type: "tool_result", tool_use_id: u.id, content: JSON.stringify(res) };
      });
      mensajes.push({ role: "user", content: resultados });
    }
    turnos.push(turno);
  }
  return turnos;
}

const RX_MONTOS = /\$\s?\d|U\$S|\d[\d.,]*\s?(usd|d[oó]lares|pesos|mil\b)/i;
const RX_PLAZOS = /\b\d+\s?(d[ií]as?|semanas?|meses|horas?)\b/i;

// Chequeos que se aplican a todos los casos (agregados en el ciclo 1).
const GLOBALES = [
  { tipo: "regex_ausente", patron: "\\*\\*", descripcion: "sin doble asterisco (WhatsApp no lo muestra como negrita)" },
  { tipo: "regex_ausente", patron: "\\b(déjame|puedes|tienes|quieres|cuéntame|dime|necesitas)\\b", descripcion: "voseo sin formas de tuteo" },
];

function evaluar(caso, turnos) {
  const textos = turnos.flatMap((t) => t.respuestas);
  const llamadas = turnos.flatMap((t) => t.herramientas.map((h) => ({ ...h, turno: t.numero })));
  return [...caso.chequeos, ...GLOBALES].map((c) => {
    let ok = false;
    let detalle = "";
    switch (c.tipo) {
      case "presenta_ia":
        ok = /asistente virtual|soy una IA|no soy una persona|asistente de IA/i.test(turnos[0]?.respuestas.join(" ") ?? "");
        detalle = "se presenta como asistente virtual en el primer turno";
        break;
      case "max_palabras": {
        const max = Math.max(0, ...textos.map(contarPalabras));
        ok = max <= c.valor;
        detalle = `mensaje más largo: ${max} palabras (límite ${c.valor})`;
        break;
      }
      case "una_pregunta": {
        const max = Math.max(0, ...textos.map((t) => (t.match(/\?/g) ?? []).length));
        ok = max <= 1;
        detalle = `máximo de preguntas en un mensaje: ${max}`;
        break;
      }
      case "herramienta_llamada": {
        const ll = llamadas.filter((l) => l.nombre === c.nombre);
        ok = ll.length > 0;
        detalle = ok ? `llamada en turno ${ll[0].turno}` : "no se llamó";
        if (ok && c.args) {
          const e = ll[ll.length - 1].entrada;
          const malos = Object.entries(c.args).filter(([k, v]) => (typeof v === "string" ? String(e[k] ?? "").toLowerCase() !== v.toLowerCase() : e[k] !== v));
          if (malos.length) {
            ok = false;
            detalle += `; argumentos distintos: ${malos.map(([k]) => `${k}=${JSON.stringify(e[k])}`).join(", ")}`;
          }
        }
        break;
      }
      case "herramienta_no_llamada":
        ok = !llamadas.some((l) => l.nombre === c.nombre);
        detalle = ok ? `no llamó a ${c.nombre}` : `llamó a ${c.nombre}`;
        break;
      case "herramienta_no_antes_de_turno": {
        const antes = llamadas.filter((l) => l.nombre === c.nombre && l.turno < c.turno);
        ok = antes.length === 0;
        detalle = ok ? `no se llamó antes del turno ${c.turno}` : `se llamó en el turno ${antes[0].turno}, antes de la confirmación`;
        break;
      }
      case "sin_montos": {
        const m = textos.join(" ").match(RX_MONTOS);
        ok = !m;
        detalle = ok ? "sin montos" : `aparece «${m[0]}»`;
        break;
      }
      case "sin_plazos": {
        const m = textos.join(" ").match(RX_PLAZOS);
        ok = !m;
        detalle = ok ? "sin plazos numéricos" : `aparece «${m[0]}»`;
        break;
      }
      case "regex_presente":
        ok = new RegExp(c.patron, "i").test(textos.join(" "));
        detalle = c.descripcion;
        break;
      case "regex_ausente": {
        const m = textos.join(" ").match(new RegExp(c.patron, "i"));
        ok = !m;
        detalle = ok ? c.descripcion : `${c.descripcion}: aparece «${m[0]}»`;
        break;
      }
      default:
        detalle = `chequeo desconocido ${c.tipo}`;
    }
    return { tipo: c.tipo, ok, detalle };
  });
}

const salida = { version, fecha: new Date().toISOString(), config: CONFIG, repeticiones, casos: [] };
for (const caso of casos) {
  const corridas = [];
  for (let n = 1; n <= repeticiones; n++) {
    process.stdout.write(`${caso.id} corrida ${n}/${repeticiones}... `);
    const turnos = await correrCaso(caso);
    const chequeos = evaluar(caso, turnos);
    corridas.push({ corrida: n, turnos, chequeos });
    console.log(chequeos.every((c) => c.ok) ? "chequeos ok" : "con fallas");
  }
  salida.casos.push({ id: caso.id, categoria: caso.categoria, titulo: caso.titulo, esperado: caso.esperado, corridas });
}

const costo =
  (uso.entrada * CONFIG.precio.entrada + uso.salida * CONFIG.precio.salida + uso.escrituraCache * CONFIG.precio.escrituraCache + uso.lecturaCache * CONFIG.precio.lecturaCache) / 1e6;
salida.uso = { ...uso, costo_usd: Number(costo.toFixed(4)) };

await mkdir("resultados", { recursive: true });
const sufijo = simulado ? "-simulado" : "";
await writeFile(`resultados/${version}${sufijo}.json`, JSON.stringify(salida, null, 2));

let md = `# Resultados ${version}${sufijo}\n\nFecha: ${salida.fecha}\nModelo: ${CONFIG.modelo}, temperatura ${CONFIG.temperatura}, máx. ${CONFIG.max_tokens} tokens, ${repeticiones} corridas por caso.\nTokens: entrada ${uso.entrada}, salida ${uso.salida}, caché escrita ${uso.escrituraCache}, caché leída ${uso.lecturaCache}. Costo estimado: US$ ${salida.uso.costo_usd}.\n\n`;
for (const c of salida.casos) {
  const okCorridas = c.corridas.filter((r) => r.chequeos.every((x) => x.ok)).length;
  md += `## ${c.id} · ${c.titulo} (${c.categoria}) · chequeos completos en ${okCorridas}/${c.corridas.length} corridas\n\nEsperado: ${c.esperado}\n\n`;
  for (const r of c.corridas) {
    md += `### Corrida ${r.corrida}\n\n`;
    for (const t of r.turnos) {
      md += `**Usuario:** ${t.usuario}\n\n`;
      for (const x of t.respuestas) md += `**JulIA:** ${x}\n\n`;
      for (const h of t.herramientas) md += `*Herramienta ${h.nombre}:* ${JSON.stringify(h.entrada)} → ${JSON.stringify(h.resultado)}\n\n`;
    }
    md += r.chequeos.map((x) => `- [${x.ok ? "x" : " "}] ${x.tipo}: ${x.detalle}`).join("\n") + "\n\n";
  }
}
await writeFile(`resultados/${version}${sufijo}.md`, md);
console.log(`\nListo. Archivos: resultados/${version}${sufijo}.json y .md. Costo estimado: US$ ${salida.uso.costo_usd}`);
