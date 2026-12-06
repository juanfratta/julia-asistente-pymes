"""Genera los flujos de n8n de JulIA como JSON importable (n8n 2.49).
Uso: python3 generar.py [--publico]  -> escribe un archivo por flujo en n8n/flujos/
Los IDs de credenciales y de subflujos se completan con ids.json (si existe)."""
import json, uuid, pathlib

AQUI = pathlib.Path(__file__).parent
SALIDA = AQUI / "flujos"
SALIDA.mkdir(exist_ok=True)
# ids.json (no versionado) tiene los ids reales de credenciales y flujos y el email del consultor.
# Con --publico se usa ids.ejemplo.json, que es lo que se publica en el repositorio.
import sys
_ARCH = "ids.ejemplo.json" if "--publico" in sys.argv or not (AQUI / "ids.json").exists() else "ids.json"
IDS = json.loads((AQUI / _ARCH).read_text())
# Fase 4: prompt v8 (ejemplos 6 y 7) y umbral calibrado con consultas etiquetadas (ver fase4/rag/calibracion.txt)
PROMPT = (AQUI.parent.parent / "fase4" / "prompts" / "v8.md").read_text().strip()
CHUNKS = json.loads((AQUI / "kb_chunks.json").read_text())
UMBRAL = 0.64
CONSULTOR_EMAIL = IDS.get("consultor_email", "consultor@ejemplo.com")
K = 4


def cred(tipo):
    c = IDS.get("credenciales", {}).get(tipo)
    return {tipo: c} if c else {}


def nodo(nombre, tipo, version, pos, params, creds=None, **extra):
    n = {"parameters": params, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, nombre + tipo)), "name": nombre,
         "type": tipo, "typeVersion": version, "position": pos}
    if creds:
        n["credentials"] = creds
    n.update(extra)
    return n


def pg(nombre, pos, query, reemplazos=None, **extra):
    p = {"operation": "executeQuery", "query": query, "options": {}}
    if reemplazos:
        p["options"]["queryReplacement"] = reemplazos
    return nodo(nombre, "n8n-nodes-base.postgres", 2.6, pos, p, cred("postgres"), **extra)


def code(nombre, pos, js, por_item=False, **extra):
    p = {"jsCode": js}
    if por_item:
        p["mode"] = "runOnceForEachItem"
    return nodo(nombre, "n8n-nodes-base.code", 2, pos, p, **extra)


def si(nombre, pos, izquierda, operador):
    return nodo(nombre, "n8n-nodes-base.if", 2.2, pos, {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
            "conditions": [{"id": str(uuid.uuid5(uuid.NAMESPACE_URL, nombre)), "leftValue": izquierda,
                            "rightValue": operador.get("right", ""), "operator": operador["op"]}],
            "combinator": "and"},
        "options": {}})


VERDADERO = {"op": {"type": "boolean", "operation": "true", "singleValue": True}}


def disparador_subflujo(campos):
    return nodo("Entrada", "n8n-nodes-base.executeWorkflowTrigger", 1.1, [0, 0], {
        "inputSource": "workflowInputs",
        "workflowInputs": {"values": [{"name": n, "type": t} for n, t in campos]}})


def conectar(*pares):
    c = {}
    for origen, destino, *salida in pares:
        idx = salida[0] if salida else 0
        lst = c.setdefault(origen, {"main": []})["main"]
        while len(lst) <= idx:
            lst.append([])
        lst[idx].append({"node": destino, "type": "main", "index": 0})
    return c


def flujo(nombre, nodos, conexiones, extra_conn=None, error=True):
    conn = conexiones
    for k, v in (extra_conn or {}).items():
        conn.setdefault(k, {}).update(v)
    settings = {"executionOrder": "v1", "callerPolicy": "workflowsFromSameOwner", "timezone": "America/Argentina/Buenos_Aires"}
    if error and IDS.get("flujos", {}).get("errores"):
        settings["errorWorkflow"] = IDS["flujos"]["errores"]
    return {"name": nombre, "nodes": nodos, "connections": conn, "settings": settings}


EVENTO = """insert into public.eventos (entorno, canal, session_id, tipo, latencia_ms, rag_top_sim, rag_aceptados, detalle)
values ($1, $2, $3, $4, $5::int, $6::float8, $7::int, $8::jsonb) returning id"""

# ---------------------------------------------------------------------------
# 1. Herramienta: buscar en la base de conocimiento
# ---------------------------------------------------------------------------
buscar = flujo("JulIA · Herramienta · Buscar base", [
    disparador_subflujo([("consulta", "string"), ("session_id", "string"), ("canal", "string"), ("entorno", "string")]),
    code("Inicio", [220, 0], """const c = String($json.consulta || '').trim().slice(0, 500);
return { json: { ...$json, consulta: c, t0: Date.now() } };""", por_item=True),
    nodo("Embeber consulta", "n8n-nodes-base.httpRequest", 4.2, [440, 0], {
        "method": "POST",
        "url": "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent",
        "authentication": "predefinedCredentialType", "nodeCredentialType": "googlePalmApi",
        "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ content: { parts: [{ text: $json.consulta }] }, taskType: 'RETRIEVAL_QUERY', outputDimensionality: 768 }) }}",
        "options": {"timeout": 10000}}, cred("googlePalmApi"),
        retryOnFail=True, maxTries=3, waitBetweenTries=1000, onError="continueRegularOutput"),
    code("Preparar vector", [660, 0], """const v = $json.embedding?.values;
if (!Array.isArray(v)) return { json: { vector: null, error: $json.error?.message || 'sin embedding' } };
const n = Math.hypot(...v);
return { json: { vector: '[' + v.map(x => (x / n).toFixed(7)).join(',') + ']' } };""", por_item=True),
    pg("Buscar en Supabase", [880, 0],
       f"select doc_id, doc_titulo, seccion, contenido, similitud from public.buscar_kb($1::extensions.vector, {K})",
       "={{ [ $json.vector || '[' + Array(768).fill(0).join(',') + ']' ] }}",
       alwaysOutputData=True, onError="continueRegularOutput"),
    code("Filtrar y formatear", [1100, 0], f"""const UMBRAL = {UMBRAL};
const ini = $('Inicio').first().json;
const prep = $('Preparar vector').first().json;
const filas = $input.all().map(i => i.json).filter(f => f && f.contenido);
const top = filas.length ? Math.max(...filas.map(f => Number(f.similitud))) : null;
const ok = prep.vector ? filas.filter(f => Number(f.similitud) >= UMBRAL) : [];
let resultado;
if (!prep.vector) resultado = 'SIN_RESULTADOS: la búsqueda no está disponible en este momento.';
else if (!ok.length) resultado = 'SIN_RESULTADOS: la base no tiene información sobre esto.';
else resultado = ok.map((f, i) => `[Fragmento ${{i + 1}} · ${{f.doc_titulo}} › ${{f.seccion}}]\\n${{f.contenido}}`).join('\\n\\n');
return [{{ json: {{
  resultado, entorno: ini.entorno || 'prod', canal: ini.canal || 'web', session_id: ini.session_id || null,
  latencia_ms: Date.now() - ini.t0, top_sim: top, aceptados: ok.length,
  detalle: JSON.stringify({{ consulta: ini.consulta, umbral: UMBRAL, k: {K}, error: prep.error || null,
    fuentes: filas.map(f => ({{ doc: f.doc_id, seccion: f.seccion, sim: Number(Number(f.similitud).toFixed(3)) }})) }})
}} }}];"""),
    pg("Registrar búsqueda", [1320, 0], EVENTO,
       "={{ [ $json.entorno, $json.canal, $json.session_id, 'rag', $json.latencia_ms, $json.top_sim, $json.aceptados, $json.detalle ] }}",
       onError="continueRegularOutput"),
    code("Devolver", [1540, 0], "return [{ json: { resultado: $('Filtrar y formatear').first().json.resultado } }];"),
], conectar(("Entrada", "Inicio"), ("Inicio", "Embeber consulta"), ("Embeber consulta", "Preparar vector"),
            ("Preparar vector", "Buscar en Supabase"), ("Buscar en Supabase", "Filtrar y formatear"),
            ("Filtrar y formatear", "Registrar búsqueda"), ("Registrar búsqueda", "Devolver")))

# Fallas de las herramientas. "falla": sabemos que no se guardó. "incierto": se cortó la conexión o venció
# el tiempo y no sabemos si la base llegó a guardar; el modelo no tiene que afirmar ni negar el registro.
INYECCION = """if ($json.simular === 'falla') throw new Error('Simulación de prueba: la base rechazó la operación');
if ($json.simular === 'incierto') throw new Error('Simulación de prueba: timeout exceeded while waiting for the database');
return { json: $json };"""
CLASIFICAR = r"""const o = $('__ORIGEN__').first().json;
const msg = String($json.error?.message || $json.error || $json.message || 'error desconocido');
const incierto = /timeout|timed out|ETIMEDOUT|terminated|ECONNRESET|socket hang up/i.test(msg);
const registro = '__HERR__' === 'registrar_contacto';
const estado = incierto ? 'incierto' : 'error';
const mensaje = incierto
  ? (registro ? 'No se pudo confirmar si la consulta quedó registrada. Decile al usuario que hubo un problema técnico y que no pudiste confirmar el registro. No digas que quedó registrada ni que no quedó, y no prometas que el consultor se va a comunicar.'
              : 'No se pudo confirmar si el aviso le llegó al consultor. Decile al usuario que hubo un problema técnico y que puede volver a escribir más tarde. No digas que el aviso se envió.')
  : (registro ? 'No se pudo registrar por un problema técnico. Decile al usuario que su consulta no quedó registrada y que puede intentar de nuevo en un rato o pedir que le pases el aviso al consultor. No digas que quedó registrada.'
              : 'No se pudo pasar el aviso por un problema técnico. Decile al usuario que no se pudo avisar al consultor y que puede intentar de nuevo en un rato. No digas que el aviso se envió.');
return { json: { estado, codigo: incierto ? 'resultado_incierto' : 'falla_tecnica', mensaje,
  entorno: o.entorno, canal: o.canal, session_id: o.session_id, latencia_ms: Date.now() - o.t0, tipo_evento: 'error',
  detalle: JSON.stringify({ herramienta: '__HERR__', estado, error: msg.slice(0, 300), simulado: !!o.simular }) } };"""

# ---------------------------------------------------------------------------
# 2. Herramienta: registrar contacto
# ---------------------------------------------------------------------------
registrar = flujo("JulIA · Herramienta · Registrar contacto", [
    disparador_subflujo([("nombre", "string"), ("email", "string"), ("rubro", "string"), ("problema_resumen", "string"),
                         ("problema_textual", "string"), ("origen_audio", "boolean"), ("consentimiento", "boolean"),
                         ("session_id", "string"), ("canal", "string"), ("telefono", "string"), ("entorno", "string")]),
    code("Validar", [220, 0], r"""const d = $json;
const t = (x) => String(x ?? '').trim();
const email = t(d.email).toLowerCase();
const faltan = ['nombre', 'email', 'rubro', 'problema_resumen', 'problema_textual'].filter(k => !t(d[k]));
let codigo = null;
if (faltan.length) codigo = 'faltan_datos';
else if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) codigo = 'email_invalido';
else if (d.consentimiento !== true && String(d.consentimiento).toLowerCase() !== 'true') codigo = 'sin_consentimiento';
const mensajes = {
  faltan_datos: `Faltan datos: ${faltan.join(', ')}. Pedile al usuario solo lo que falta.`,
  email_invalido: 'El email no tiene un formato válido. Pedile al usuario que lo revise.',
  sin_consentimiento: 'El usuario no aceptó el uso de sus datos. No registres; preguntale si quiere aceptar o prefiere hablar con una persona.',
};
return { json: {
  valido: !codigo, codigo, mensaje: codigo ? mensajes[codigo] : null,
  nombre: t(d.nombre), email, rubro: t(d.rubro), problema_resumen: t(d.problema_resumen), problema_textual: t(d.problema_textual),
  origen_audio: d.origen_audio === true || String(d.origen_audio).toLowerCase() === 'true',
  session_id: t(d.session_id), canal: t(d.canal) || 'web', telefono: t(d.telefono) || null, entorno: t(d.entorno) || 'prod', t0: Date.now(),
  // Inyección de fallas: solo en el entorno de prueba y con dominios reservados (.invalid, RFC 2606)
  simular: t(d.entorno) === 'prueba' ? (email.endsWith('@falla.invalid') ? 'falla' : email.endsWith('@incierto.invalid') ? 'incierto' : null) : null,
  // Falla de envío de la confirmación: el registro se guarda igual (estados separados)
  simular_mail: t(d.entorno) === 'prueba' && email.endsWith('@fallamail.invalid')
} };""", por_item=True),
    si("¿Datos válidos?", [440, 0], "={{ $json.valido }}", VERDADERO),
    code("Inyección de fallas", [550, -200], INYECCION, por_item=True, onError="continueErrorOutput"),
    pg("Guardar contacto", [660, -100],
       "select id, nuevo from public.registrar_contacto($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::boolean)",
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.telefono, $json.nombre, $json.email, $json.rubro, $json.problema_resumen, $json.problema_textual, $json.origen_audio ] }}",
       onError="continueErrorOutput", retryOnFail=True, maxTries=2, waitBetweenTries=1000),
    code("Clasificar falla", [880, 300], CLASIFICAR.replace("__ORIGEN__", "Validar").replace("__HERR__", "registrar_contacto").replace("__ID__", "id_contacto"), por_item=True),
    code("Resultado ok", [880, -100], """const v = $('Validar').first().json;
return [{ json: { estado: 'ok', id_contacto: $json.id, nuevo: $json.nuevo,
  entorno: v.entorno, canal: v.canal, session_id: v.session_id, latencia_ms: Date.now() - v.t0,
  email: v.email, nombre: v.nombre, rubro: v.rubro, problema_resumen: v.problema_resumen, telefono: v.telefono, simular_mail: v.simular_mail,
  detalle: JSON.stringify({ herramienta: 'registrar_contacto', estado: 'ok', nuevo: $json.nuevo }) } }];"""),
    code("Resultado error", [660, 120], """const v = $json;
return [{ json: { estado: 'error', codigo: v.codigo, mensaje: v.mensaje,
  entorno: v.entorno, canal: v.canal, session_id: v.session_id, latencia_ms: Date.now() - v.t0,
  detalle: JSON.stringify({ herramienta: 'registrar_contacto', estado: 'error', codigo: v.codigo }) } }];"""),
    pg("Registrar evento", [1100, 0], EVENTO,
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.tipo_evento || 'herramienta', $json.latencia_ms, null, null, $json.detalle ] }}",
       onError="continueRegularOutput"),
    nodo("Avisar al consultor", "n8n-nodes-base.gmail", 2.1, [1320, -100], {
        "sendTo": CONSULTOR_EMAIL,
        "subject": "={{ ($('Resultado ok').first().json.entorno === 'prueba' ? '[PRUEBA] ' : '') + 'Nueva consulta: ' + $('Resultado ok').first().json.nombre + ' · ' + $('Resultado ok').first().json.rubro }}",
        "emailType": "text",
        "message": "={{ (() => { const c = $('Resultado ok').first().json; return `Nombre: ${c.nombre}\\nEmail: ${c.email}\\nRubro: ${c.rubro}\\nTeléfono: ${c.telefono || '(chat web)'}\\nCanal: ${c.canal}\\nProblema: ${c.problema_resumen}\\n\\nFicha: ${c.id_contacto}`; })() }}",
        "options": {"appendAttribution": False}}, cred("gmailOAuth2"), onError="continueRegularOutput", disabled=not IDS.get("credenciales", {}).get("gmailOAuth2"),
        retryOnFail=True, maxTries=2, waitBetweenTries=2000),
    nodo("Confirmar al usuario", "n8n-nodes-base.gmail", 2.1, [1540, -100], {
        # En el entorno de prueba la confirmación va al consultor: los emails de la suite son ficticios.
        "sendTo": "={{ $('Resultado ok').first().json.simular_mail ? 'destinatario-invalido' : $('Resultado ok').first().json.entorno === 'prueba' ? '" + CONSULTOR_EMAIL + "' : $('Resultado ok').first().json.email }}",
        "subject": "={{ ($('Resultado ok').first().json.entorno === 'prueba' ? '[PRUEBA] ' : '') + 'Recibimos tu consulta' }}",
        "emailType": "text",
        "message": "={{ (() => { const c = $('Resultado ok').first().json; return `Hola ${c.nombre}:\\n\\nRecibimos tu consulta. Estos son los datos que registramos:\\n\\nNombre: ${c.nombre}\\nEmail: ${c.email}\\nRubro: ${c.rubro}\\nProblema: ${c.problema_resumen}\\n\\nEl consultor se va a comunicar con vos por este email o por WhatsApp. Si algún dato está mal o querés que borremos tu información, respondé este correo.\\n\\nEste mensaje lo envía el sistema de JulIA, la asistente virtual de la consultora.`; })() }}",
        "options": {"appendAttribution": False}}, cred("gmailOAuth2"), onError="continueRegularOutput", disabled=not IDS.get("credenciales", {}).get("gmailOAuth2"),
        retryOnFail=True, maxTries=2, waitBetweenTries=2000),
    code("Estado del envío", [1650, -220], """// El registro y el envío tienen estados separados: un mail fallido no revierte la ficha guardada.
const est = (n) => { if (!$(n).isExecuted) return 'no_ejecutado'; const j = $(n).first().json;
  if (j.error) return /timeout|ETIMEDOUT|ECONNRESET|socket hang up/i.test(String(j.error.message || j.error)) ? 'incierto' : 'error';
  return j.id ? 'ok' : 'desconocido'; };
const c = $('Resultado ok').first().json; const e = { consultor: est('Avisar al consultor'), persona: est('Confirmar al usuario') };
const falla = Object.values(e).some(x => x !== 'ok');
return [{ json: { entorno: c.entorno, canal: c.canal, session_id: c.session_id, tipo_evento: falla ? 'error' : 'herramienta',
  detalle: JSON.stringify({ herramienta: 'notificacion', id_contacto: c.id_contacto, estados: e, simulado: !!c.simular_mail }) } }];"""),
    pg("Registrar envío", [1760, -220], EVENTO,
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.tipo_evento, null, null, null, $json.detalle ] }}",
       onError="continueRegularOutput"),
    code("Devolver", [1760, 0], """const ok = $('Resultado ok').isExecuted ? $('Resultado ok').first().json : null;
if (ok) return [{ json: { estado: 'ok', id_contacto: ok.id_contacto, mensaje: 'Contacto registrado. Cerrá diciendo que el consultor se va a comunicar, sin plazos.' } }];
if ($('Clasificar falla').isExecuted) { const f = $('Clasificar falla').first().json; return [{ json: { estado: f.estado, codigo: f.codigo, mensaje: f.mensaje } }]; }
const e = $('Resultado error').first().json;
return [{ json: { estado: 'error', codigo: e.codigo, mensaje: e.mensaje } }];"""),
], conectar(("Entrada", "Validar"), ("Validar", "¿Datos válidos?"), ("¿Datos válidos?", "Inyección de fallas", 0),
            ("¿Datos válidos?", "Resultado error", 1), ("Inyección de fallas", "Guardar contacto", 0),
            ("Inyección de fallas", "Clasificar falla", 1), ("Guardar contacto", "Resultado ok", 0),
            ("Guardar contacto", "Clasificar falla", 1), ("Clasificar falla", "Registrar evento"),
            ("Resultado ok", "Registrar evento"), ("Resultado error", "Registrar evento"),
            ("Registrar evento", "Avisar al consultor"), ("Avisar al consultor", "Confirmar al usuario"),
            ("Confirmar al usuario", "Estado del envío"), ("Estado del envío", "Registrar envío"), ("Registrar envío", "Devolver")))
# Si vino por el camino de error, los nodos de Gmail no tienen qué enviar: se saltean con un IF.
registrar["nodes"].append(si("¿Se registró?", [1320, 120], "={{ $('Resultado ok').isExecuted }}", VERDADERO))
registrar["connections"]["Registrar evento"] = {"main": [[{"node": "¿Se registró?", "type": "main", "index": 0}]]}
registrar["connections"]["¿Se registró?"] = {"main": [[{"node": "Avisar al consultor", "type": "main", "index": 0}],
                                                      [{"node": "Devolver", "type": "main", "index": 0}]]}

# ---------------------------------------------------------------------------
# 3. Herramienta: derivar a una persona
# ---------------------------------------------------------------------------
derivar = flujo("JulIA · Herramienta · Derivar", [
    disparador_subflujo([("motivo", "string"), ("resumen", "string"), ("contacto", "string"), ("session_id", "string"),
                         ("canal", "string"), ("telefono", "string"), ("entorno", "string")]),
    code("Normalizar", [220, 0], """const m = ['pedido_del_usuario', 'urgencia', 'fuera_de_alcance', 'error_del_sistema'];
const t = (x) => String(x ?? '').trim();
return { json: { motivo: m.includes(t($json.motivo)) ? t($json.motivo) : 'pedido_del_usuario',
  resumen: t($json.resumen) || '(sin resumen)', contacto: t($json.contacto) || null,
  session_id: t($json.session_id), canal: t($json.canal) || 'web', telefono: t($json.telefono) || null,
  entorno: t($json.entorno) || 'prod', t0: Date.now(),
  simular: t($json.entorno) === 'prueba' ? (/@falla\\.invalid\\b/i.test(t($json.contacto)) ? 'falla' : /@incierto\\.invalid\\b/i.test(t($json.contacto)) ? 'incierto' : null) : null } };""", por_item=True),
    code("Inyección de fallas", [330, -200], INYECCION, por_item=True, onError="continueErrorOutput"),
    pg("Guardar derivación", [440, 0],
       "insert into public.derivaciones (entorno, canal, session_id, telefono, contacto, motivo, resumen) values ($1, $2, $3, $4, $5, $6, $7) returning id",
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.telefono, $json.contacto, $json.motivo, $json.resumen ] }}",
       onError="continueErrorOutput"),
    code("Clasificar falla", [660, 300], CLASIFICAR.replace("__ORIGEN__", "Normalizar").replace("__HERR__", "derivar_a_persona").replace("__ID__", "id_derivacion"), por_item=True),
    code("Preparar evento", [660, 0], """const n = $('Normalizar').first().json;
return [{ json: { ...n, id_derivacion: $json.id, latencia_ms: Date.now() - n.t0,
  detalle: JSON.stringify({ herramienta: 'derivar_a_persona', motivo: n.motivo, con_contacto: !!(n.telefono || n.contacto) }) } }];"""),
    pg("Registrar evento", [880, 0], EVENTO,
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.tipo_evento || 'herramienta', $json.latencia_ms, null, null, $json.detalle ] }}",
       onError="continueRegularOutput"),
    si("¿Se derivó?", [1000, 120], "={{ $('Preparar evento').isExecuted }}", VERDADERO),
    nodo("Avisar al consultor", "n8n-nodes-base.gmail", 2.1, [1100, 0], {
        "sendTo": CONSULTOR_EMAIL,
        "subject": "={{ (() => { const d = $('Preparar evento').first().json; return (d.entorno === 'prueba' ? '[PRUEBA] ' : '') + (d.motivo === 'urgencia' ? 'URGENTE · ' : '') + 'Pedido de hablar con una persona'; })() }}",
        "emailType": "text",
        "message": "={{ (() => { const d = $('Preparar evento').first().json; return `Motivo: ${d.motivo}\\nCanal: ${d.canal}\\nTeléfono: ${d.telefono || '-'}\\nContacto dejado: ${d.contacto || '-'}\\n\\n${d.resumen}\\n\\nDerivación: ${d.id_derivacion}`; })() }}",
        "options": {"appendAttribution": False}}, cred("gmailOAuth2"), onError="continueRegularOutput", disabled=not IDS.get("credenciales", {}).get("gmailOAuth2"),
        retryOnFail=True, maxTries=2, waitBetweenTries=2000),
    code("Estado del envío", [1210, -160], """const d = $('Preparar evento').first().json; const j = $('Avisar al consultor').first().json;
const e = j.error ? (/timeout|ETIMEDOUT|ECONNRESET|socket hang up/i.test(String(j.error.message || j.error)) ? 'incierto' : 'error') : (j.id ? 'ok' : 'desconocido');
return [{ json: { entorno: d.entorno, canal: d.canal, session_id: d.session_id, tipo_evento: e === 'ok' ? 'herramienta' : 'error',
  detalle: JSON.stringify({ herramienta: 'notificacion', id_derivacion: d.id_derivacion, estados: { consultor: e } }) } }];"""),
    pg("Registrar envío", [1320, -160], EVENTO,
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.tipo_evento, null, null, null, $json.detalle ] }}",
       onError="continueRegularOutput"),
    code("Devolver", [1320, 0], """if (!$('Preparar evento').isExecuted) { const f = $('Clasificar falla').first().json; return [{ json: { estado: f.estado, codigo: f.codigo, mensaje: f.mensaje } }]; }
const d = $('Preparar evento').first().json;
return [{ json: { estado: 'ok', id_derivacion: d.id_derivacion,
  mensaje: d.canal === 'whatsapp' ? 'Aviso enviado. Decí que el consultor se va a comunicar por este WhatsApp, sin plazos.'
    : (d.contacto ? 'Aviso enviado con el contacto que dejó. Decí que el consultor le va a escribir ahí, sin plazos.'
                  : 'Aviso enviado sin datos de contacto. Decí que el consultor no va a tener cómo responderle a menos que vuelva a escribir.') } }];"""),
], conectar(("Entrada", "Normalizar"), ("Normalizar", "Inyección de fallas"), ("Inyección de fallas", "Guardar derivación", 0),
            ("Inyección de fallas", "Clasificar falla", 1), ("Guardar derivación", "Preparar evento", 0),
            ("Guardar derivación", "Clasificar falla", 1), ("Clasificar falla", "Registrar evento"),
            ("Preparar evento", "Registrar evento"), ("Registrar evento", "¿Se derivó?"),
            ("¿Se derivó?", "Avisar al consultor", 0), ("¿Se derivó?", "Devolver", 1), ("Avisar al consultor", "Estado del envío"),
            ("Estado del envío", "Registrar envío"), ("Registrar envío", "Devolver")))

# ---------------------------------------------------------------------------
# 4. Flujo de errores
# ---------------------------------------------------------------------------
errores = flujo("JulIA · Errores", [
    nodo("Error", "n8n-nodes-base.errorTrigger", 1, [0, 0], {}),
    code("Preparar", [220, 0], """const e = $json.execution || {};
return [{ json: { detalle: JSON.stringify({ flujo: $json.workflow?.name, nodo: e.lastNodeExecuted, error: e.error?.message, ejecucion: e.id, url: e.url }) } }];"""),
    pg("Registrar error", [440, 0], EVENTO,
       "={{ [ 'prod', 'sistema', null, 'error', null, null, null, $json.detalle ] }}", onError="continueRegularOutput"),
    nodo("Alertar", "n8n-nodes-base.gmail", 2.1, [660, 0], {
        "sendTo": CONSULTOR_EMAIL,
        "subject": "={{ 'JulIA · error en ' + $('Error').first().json.workflow.name }}",
        "emailType": "text",
        "message": "={{ (() => { const e = $('Error').first().json.execution || {}; return `Nodo: ${e.lastNodeExecuted}\\nError: ${e.error?.message}\\nEjecución: ${e.url}`; })() }}",
        "options": {"appendAttribution": False}}, cred("gmailOAuth2"), onError="continueRegularOutput", disabled=not IDS.get("credenciales", {}).get("gmailOAuth2")),
], conectar(("Error", "Preparar"), ("Preparar", "Registrar error"), ("Registrar error", "Alertar")), error=False)

# ---------------------------------------------------------------------------
# 5. Mantenimiento diario: vence sesiones, mantiene viva la base y controla umbrales
# ---------------------------------------------------------------------------
mantenimiento = flujo("JulIA · Mantenimiento diario", [
    nodo("Todos los días 7:00", "n8n-nodes-base.scheduleTrigger", 1.2, [0, 0], {
        "rule": {"interval": [{"triggerAtHour": 7}]}}),
    pg("Vencer sesiones y medir", [220, 0], """with v as (select public.vencer_sesiones() as borradas),
m as (select * from public.v_metricas_dia where entorno = 'prod' and dia = date_trunc('day', now() - interval '1 day')),
n as (select * from public.v_negocio_dia where entorno = 'prod' and dia = date_trunc('day', now() - interval '1 day'))
select v.borradas, m.conversaciones, m.turnos, m.latencia_p95_ms, m.busquedas_rag, m.rag_sim_promedio, m.rag_sin_resultado,
       m.validador_disparos, m.guardas_disparadas, m.errores, n.contactos, n.derivaciones
from v left join m on true left join n on true"""),
    code("Controlar umbrales", [440, 0], """const m = $json;
const alertas = [];
if ((m.errores || 0) > 0) alertas.push(`${m.errores} errores`);
if ((m.latencia_p95_ms || 0) > 15000) alertas.push(`latencia p95 de ${Math.round(m.latencia_p95_ms)} ms`);
if (m.busquedas_rag >= 5 && m.rag_sin_resultado / m.busquedas_rag > 0.5) alertas.push(`${m.rag_sin_resultado} de ${m.busquedas_rag} búsquedas sin resultado`);
if ((m.validador_disparos || 0) > 3) alertas.push(`${m.validador_disparos} respuestas corregidas por el validador`);
return [{ json: { alertas, hay_alertas: alertas.length > 0,
  resumen: `Ayer: ${m.conversaciones || 0} conversaciones, ${m.turnos || 0} turnos, ${m.contactos || 0} contactos, ${m.derivaciones || 0} derivaciones, ${m.busquedas_rag || 0} búsquedas en la base. Sesiones vencidas borradas: ${m.borradas}.`,
  detalle: JSON.stringify(m) } }];"""),
    pg("Registrar mantenimiento", [660, 0], EVENTO,
       "={{ [ 'prod', 'sistema', null, 'mantenimiento', null, null, null, $json.detalle ] }}", onError="continueRegularOutput"),
    si("¿Hay alertas?", [880, 0], "={{ $('Controlar umbrales').first().json.hay_alertas }}", VERDADERO),
    nodo("Enviar alerta", "n8n-nodes-base.gmail", 2.1, [1100, -100], {
        "sendTo": CONSULTOR_EMAIL,
        "subject": "JulIA · alertas del día",
        "emailType": "text",
        "message": "={{ $('Controlar umbrales').first().json.alertas.join('\\n') + '\\n\\n' + $('Controlar umbrales').first().json.resumen }}",
        "options": {"appendAttribution": False}}, cred("gmailOAuth2"), onError="continueRegularOutput", disabled=not IDS.get("credenciales", {}).get("gmailOAuth2")),
], conectar(("Todos los días 7:00", "Vencer sesiones y medir"), ("Vencer sesiones y medir", "Controlar umbrales"),
            ("Controlar umbrales", "Registrar mantenimiento"), ("Registrar mantenimiento", "¿Hay alertas?"),
            ("¿Hay alertas?", "Enviar alerta", 0)))

# ---------------------------------------------------------------------------
# 6. Indexación de la base de conocimiento
# ---------------------------------------------------------------------------
indexar = flujo("JulIA · Indexar base de conocimiento", [
    nodo("Ejecutar a mano", "n8n-nodes-base.manualTrigger", 1, [0, 0], {}),
    code("Fragmentos", [220, 0], "// Generado desde kb/*.md con generar.py. Para cambiar la base: editar kb/, regenerar y volver a importar.\n"
         "const FRAGMENTOS = " + json.dumps(CHUNKS, ensure_ascii=False) + ";\nreturn FRAGMENTOS.map(f => ({ json: f }));"),
    code("Armar pedido", [440, 0], """const items = $input.all().map(i => i.json);
return [{ json: { fragmentos: items, cuerpo: JSON.stringify({ requests: items.map(f => ({
  model: 'models/gemini-embedding-001', content: { parts: [{ text: f.contenido }] },
  taskType: 'RETRIEVAL_DOCUMENT', title: `${f.doc_titulo} — ${f.seccion}`, outputDimensionality: 768 })) }) } }];"""),
    nodo("Embeber fragmentos", "n8n-nodes-base.httpRequest", 4.2, [660, 0], {
        "method": "POST",
        "url": "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents",
        "authentication": "predefinedCredentialType", "nodeCredentialType": "googlePalmApi",
        "sendBody": True, "specifyBody": "json", "jsonBody": "={{ $json.cuerpo }}",
        "options": {"timeout": 60000}}, cred("googlePalmApi"), retryOnFail=True, maxTries=3, waitBetweenTries=3000),
    code("Armar filas", [880, 0], """const frags = $('Armar pedido').first().json.fragmentos;
const embs = $json.embeddings;
if (!Array.isArray(embs) || embs.length !== frags.length) throw new Error(`Se esperaban ${frags.length} embeddings y llegaron ${embs?.length}`);
return frags.map((f, i) => { const v = embs[i].values; const n = Math.hypot(...v);
  return { json: { ...f, vector: '[' + v.map(x => (x / n).toFixed(7)).join(',') + ']' } }; });"""),
    pg("Guardar fragmento", [1100, 0], """insert into public.kb_chunks (doc_id, doc_titulo, seccion, contenido, tokens_aprox, version, hash, embedding, indexado_en)
values ($1, $2, $3, $4, $5::int, $6, $7, $8::extensions.vector, now())
on conflict (doc_id, seccion) do update set doc_titulo = excluded.doc_titulo, contenido = excluded.contenido,
  tokens_aprox = excluded.tokens_aprox, version = excluded.version, hash = excluded.hash,
  embedding = excluded.embedding, indexado_en = now()
returning id""",
       "={{ [ $json.doc_id, $json.doc_titulo, $json.seccion, $json.contenido, $json.tokens_aprox, $json.version, $json.hash, $json.vector ] }}"),
    code("Claves vigentes", [1320, 0], """const f = $('Armar filas').all().map(i => i.json);
return [{ json: { claves: JSON.stringify(f.map(x => x.doc_id + '::' + x.seccion)), total: f.length } }];"""),
    pg("Borrar secciones viejas", [1540, 0], """with b as (delete from public.kb_chunks where (doc_id || '::' || seccion) <> all (select jsonb_array_elements_text($1::jsonb)) returning 1)
select (select count(*) from b) as borradas, (select count(*) from public.kb_chunks) as total""",
       "={{ [ $json.claves ] }}"),
], conectar(("Ejecutar a mano", "Fragmentos"), ("Fragmentos", "Armar pedido"), ("Armar pedido", "Embeber fragmentos"),
            ("Embeber fragmentos", "Armar filas"), ("Armar filas", "Guardar fragmento"), ("Guardar fragmento", "Claves vigentes"),
            ("Claves vigentes", "Borrar secciones viejas")))
indexar["nodes"][-2]["executeOnce"] = True  # "Claves vigentes" corre una sola vez aunque entren 50 ítems


# ---------------------------------------------------------------------------
# 7. Flujo principal: el agente
# ---------------------------------------------------------------------------
def herramienta(nombre, pos, flujo_id, descripcion, campos_ia, campos_ctx):
    schema, valor = [], {}
    for n, t, d in campos_ia:
        valor[n] = "={{ $fromAI('%s', `%s`, '%s') }}" % (n, d, t)
        schema.append(n)
    for n, expr in campos_ctx:
        valor[n] = expr
        schema.append(n)
    tipos = {n: t for n, t, _ in campos_ia}
    return nodo(nombre, "@n8n/n8n-nodes-langchain.toolWorkflow", 2.2, pos, {
        "description": descripcion,
        "workflowId": {"__rl": True, "value": flujo_id or "", "mode": "id"},
        "workflowInputs": {
            "mappingMode": "defineBelow", "value": valor, "matchingColumns": [],
            "schema": [{"id": n, "displayName": n, "required": False, "defaultMatch": False, "display": True,
                        "canBeUsedToMatch": True, "type": tipos.get(n, "string"), "removed": False} for n in schema],
            "attemptToConvertTypes": False, "convertFieldsToString": False}})


CTX = lambda campo: "={{ $('Aplicar guardas').first().json.%s }}" % campo
ctx_comun = [("session_id", CTX("session_id")), ("canal", CTX("canal")), ("entorno", CTX("entorno"))]
F = IDS.get("flujos", {})

sistema = "=" + PROMPT.replace("{{CANAL}}", "{{ $json.canal === 'web' ? 'chat web (no tenemos el teléfono de la persona)' : 'WhatsApp' }}") \
                     .replace("{{REGISTRADO}}", "{{ $json.registrado ? 'sí' : 'no' }}")

agente = flujo("JulIA · Agente", [
    # --- Entrada web ---
    nodo("Chat web", "@n8n/n8n-nodes-langchain.chatTrigger", 1.3, [0, 0], {
        "public": True, "mode": "hostedChat", "authentication": "none",
        "initialMessages": "Escribí tu consulta para hablar con JulIA, la asistente virtual de la consultora. JulIA es una inteligencia artificial.",
        "options": {"title": "JulIA", "subtitle": "Asistente virtual de la consultora · Es una IA",
                    "inputPlaceholder": "Escribí tu consulta…", "responseMode": "lastNode", "loadPreviousSession": "notSupported"}},
        webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "julia-chat-web"))),
    code("Normalizar web", [220, 0], """const sid = String($json.sessionId || '');
const meta = $json.metadata || {};
const entorno = meta.entorno === 'prueba' || sid.startsWith('suite-') ? 'prueba' : 'prod';
return { json: { canal: 'web', session_id: 'web:' + sid, telefono: null, tipo: 'texto',
  texto: String($json.chatInput || '').trim(), origen_audio: false, entorno, t0: Date.now() } };""", por_item=True),
    # --- Entrada WhatsApp ---
    nodo("WhatsApp", "n8n-nodes-base.whatsAppTrigger", 1, [0, 300], {"updates": ["messages"], "options": {}},
         cred("whatsAppTriggerApi"), webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "julia-whatsapp")),
         disabled=not IDS.get("credenciales", {}).get("whatsAppTriggerApi")),
    code("Normalizar WhatsApp", [220, 300], """const out = [];
for (const it of $input.all()) {
  const v = it.json.value || it.json;
  for (const m of (v.messages || [])) {
    const base = { canal: 'whatsapp', session_id: 'wa:' + m.from, telefono: m.from, entorno: 'prod', t0: Date.now() };
    if (m.type === 'text') out.push({ json: { ...base, tipo: 'texto', texto: String(m.text?.body || '').trim(), origen_audio: false } });
    else if (m.type === 'audio') out.push({ json: { ...base, tipo: 'audio', media_id: m.audio?.id, texto: '', origen_audio: true } });
    else out.push({ json: { ...base, tipo: 'otro', texto: '', origen_audio: false } });
  }
}
return out;"""),
    si("¿Es audio?", [440, 300], "={{ $json.tipo }}", {"op": {"type": "string", "operation": "equals"}, "right": "audio"}),
    nodo("Pedir URL del audio", "n8n-nodes-base.whatsApp", 1.1, [660, 200], {
        "resource": "media", "operation": "mediaUrlGet", "mediaGetId": "={{ $json.media_id }}"}, cred("whatsAppApi"), disabled=not IDS.get("credenciales", {}).get("whatsAppApi")),
    nodo("Descargar audio", "n8n-nodes-base.httpRequest", 4.2, [880, 200], {
        "url": "={{ $json.url }}", "authentication": "predefinedCredentialType", "nodeCredentialType": "whatsAppApi",
        "options": {"response": {"response": {"responseFormat": "file"}}, "timeout": 20000}}, cred("whatsAppApi"), disabled=not IDS.get("credenciales", {}).get("whatsAppApi")),
    nodo("Transcribir audio", "@n8n/n8n-nodes-langchain.googleGemini", 1, [1100, 200], {
        "resource": "audio", "operation": "transcribe",
        "modelId": {"__rl": True, "value": "models/gemini-2.5-flash", "mode": "id"},
        "inputType": "binary", "binaryPropertyName": "data", "options": {}}, cred("googlePalmApi"),
        onError="continueRegularOutput"),
    code("Texto del audio", [1320, 200], """const o = $('¿Es audio?').first().json;
const j = $json;
const texto = j.content?.parts?.map(p => p.text).join(' ') || j.text || j.transcription || '';
return { json: { ...o, texto: String(texto).trim(), tipo: texto ? 'texto' : 'otro' } };""", por_item=True),
    # --- Común ---
    code("Contexto", [1540, 0], "return { json: $json };", por_item=True),
    pg("Consultar estado", [1760, 0], """select
  (select count(*) from public.eventos where session_id = $1 and tipo = 'turno' and creado > now() - interval '1 hour')::int as turnos_hora,
  exists (select 1 from public.contactos where entorno = $2 and (session_id = $1 or clave = $3)) as registrado""",
       "={{ [ $json.session_id, $json.entorno, $json.telefono || '-' ] }}", onError="continueRegularOutput", alwaysOutputData=True),
    code("Aplicar guardas", [1980, 0], """const c = $('Contexto').first().json;
const e = $json || {};
let texto = c.texto || '';
let bloqueado = false, motivo = null, respuesta = null;
if (c.tipo === 'otro') { bloqueado = true; motivo = 'tipo_no_soportado'; respuesta = 'Por ahora puedo leer mensajes de texto y audios. ¿Me lo contás por escrito?'; }
else if (!texto) { bloqueado = true; motivo = 'vacio'; respuesta = 'No me llegó ningún texto. ¿Me lo escribís de nuevo?'; }
else if ((e.turnos_hora || 0) >= 30) { bloqueado = true; motivo = 'limite_por_hora'; respuesta = 'Llegamos al límite de mensajes de esta conversación por ahora. Si querés, te paso con el consultor.'; }
if (texto.length > 1500) { texto = texto.slice(0, 1500); motivo = motivo || 'recortado'; }
// Prueba de contingencia: solo en el entorno de prueba, simula que el modelo no respondió.
const simular_caida = c.entorno === 'prueba' && texto.includes('[simular-caida-modelo]');
return { json: { ...c, texto, registrado: !!e.registrado, turnos_hora: e.turnos_hora || 0, bloqueado, motivo_guarda: motivo, respuesta_fija: respuesta, simular_caida } };""", por_item=True),
    si("¿Bloqueado?", [2200, 0], "={{ $json.bloqueado }}", VERDADERO),
    code("Respuesta de guarda", [2420, -200], """return { json: { ...$json, salida_modelo: null, herramientas: [], validador: null, respuesta: $json.respuesta_fija } };""", por_item=True),
    nodo("JulIA", "@n8n/n8n-nodes-langchain.agent", 3.1, [2420, 100], {
        "promptType": "define",
        "text": "={{ ($json.origen_audio ? '[audio transcripto] ' : '') + $json.texto }}",
        "options": {"systemMessage": sistema, "maxIterations": 6, "returnIntermediateSteps": True, "enableStreaming": False}},
        onError="continueRegularOutput"),
    nodo("Claude Haiku 4.5", "@n8n/n8n-nodes-langchain.lmChatAnthropic", 1.3, [2280, 340], {
        "model": {"__rl": True, "mode": "id", "value": "claude-haiku-4-5"},
        "options": {"maxTokensToSample": 400, "temperature": 0.3}}, cred("anthropicApi")),
    nodo("Memoria de sesión", "@n8n/n8n-nodes-langchain.memoryPostgresChat", 1.3, [2420, 340], {
        "sessionIdType": "customKey", "sessionKey": "={{ $json.session_id }}",
        "tableName": "n8n_chat_histories", "contextWindowLength": 20}, cred("postgres")),
    herramienta("buscar_base_conocimiento", [2560, 340], F.get("buscar"),
        "Busca en los documentos de la consultora: casos típicos por rubro, el detalle de cómo trabaja, preguntas frecuentes, privacidad y datos personales, y términos. Usala solo para preguntas informativas que el catálogo no responde. Nunca pongas datos personales del usuario en la consulta.",
        [("consulta", "string", "La pregunta del usuario reformulada en términos generales, sin nombres, emails ni teléfonos.")], ctx_comun),
    herramienta("registrar_contacto", [2700, 340], F.get("registrar"),
        "Registra la ficha de un contacto para que el consultor se comunique. Usala solo cuando el usuario ya confirmó el resumen de sus datos y aceptó el uso de sus datos. El teléfono lo agrega el sistema; no lo pidas ni lo envíes.",
        [("nombre", "string", "Nombre del usuario tal como lo dio."),
         ("email", "string", "Email confirmado por el usuario, copiado letra por letra."),
         ("rubro", "string", "Rubro o tipo de negocio, en pocas palabras."),
         ("problema_resumen", "string", "Resumen del problema en una o dos oraciones, confirmado por el usuario."),
         ("problema_textual", "string", "Descripción del problema con las palabras del usuario."),
         ("origen_audio", "boolean", "true si algún dato llegó por un audio transcripto."),
         ("consentimiento", "boolean", "true solo si el usuario aceptó explícitamente el uso de sus datos.")],
        ctx_comun + [("telefono", CTX("telefono"))]),
    herramienta("derivar_a_persona", [2840, 340], F.get("derivar"),
        "Avisa al consultor para que continúe la conversación con una persona. Usala cuando el usuario pide hablar con alguien, cuando hay urgencia o cuando la consulta excede lo que podés resolver. No requiere datos del usuario.",
        [("motivo", "string", "Uno de: pedido_del_usuario, urgencia, fuera_de_alcance, error_del_sistema."),
         ("resumen", "string", "Qué necesita el usuario, en una o dos oraciones."),
         ("contacto", "string", "Solo en el chat web: el email o WhatsApp que dejó el usuario para que le escriban. Vacío si no dejó ninguno.")],
        ctx_comun + [("telefono", CTX("telefono"))]),
    code("Validar salida", [2640, 100], r"""const c = $('Aplicar guardas').first().json;
const pasos = $json.intermediateSteps || [];
const herramientas = pasos.map(p => p.action?.tool).filter(Boolean);
const estadoDe = (t) => { const o = pasos.filter(p => p.action?.tool === t).map(p => typeof p.observation === 'string' ? p.observation : JSON.stringify(p.observation ?? ''));
  if (!o.length) return null; const u = o[o.length - 1]; const m = u.match(/"estado"\s*:\s*"(\w+)"/); const k = u.match(/"codigo"\s*:\s*"(\w+)"/);
  return (m ? m[1] : 'desconocido') + (k ? ':' + k[1] : ''); };
const base = (x) => (x || '').split(':')[0];
const tecnica = (x) => /^(incierto|desconocido)|:falla_tecnica$/.test(x || '');
const est = { registrar: estadoDe('registrar_contacto'), derivar: estadoDe('derivar_a_persona') };
let r = String($json.output || '').replace(/\*\*/g, '').trim();
const disparos = [];
const caida = !!$json.error || c.simular_caida === true;
if (caida) disparos.push('error_agente');
// El modelo propone; el sistema verifica. Una confirmación de registro o de aviso solo pasa si la herramienta devolvió ok.
// Se descartan antes las frases negadas o condicionales («no quedó registrada», «si quedó registrada», «que le pase»).
const afirmado = r.replace(/\b(no|si|sí\s+no)\s+(\S+\s+){0,4}?((qued[óo]|est[áa])\s+registrad\w*|le\s+pas[ée]\w*|le\s+avis[ée])/gi, '').replace(/\bque\s+le\s+pase\b/gi, '');
const DICE_REGISTRO = /qued[óo]\s+registrad|est[áa]\s+registrad|ya\s+(te\s+)?registr|registr[ée]\s+tu/i;
const DICE_AVISO = /le\s+pasé\s+(el\s+aviso|tu\s+consulta|tus\s+datos)|ya\s+le\s+paso\s+(el\s+aviso|tu\s+consulta)|ya\s+le\s+avis[ée]|aviso\s+(enviado|ya\s+le\s+lleg)|consultor\s+ya\s+(tiene|recibi[óo])\s+(el|tu)\s+aviso/i;
if (DICE_REGISTRO.test(afirmado) && base(est.registrar) !== 'ok' && !(c.registrado && !est.registrar)) {
  disparos.push('confirmacion_sin_registro');
  r = base(est.registrar) === 'incierto' ? 'Perdón, hubo un problema técnico y no pude confirmar si tu consulta quedó registrada. El consultor lo va a revisar.'
    : est.registrar && !tecnica(est.registrar) ? 'Todavía no pude registrar tu consulta porque hay un dato para revisar. ¿Me lo confirmás?'
    : est.registrar ? 'Perdón, hubo un problema técnico y tu consulta no quedó registrada. Podés intentarlo de nuevo en un rato o, si preferís, aviso al consultor para que te contacte.'
    : 'Antes de registrar tu consulta necesito que confirmes el resumen y que aceptes que el consultor te contacte. ¿Está todo bien?';
} else if (DICE_AVISO.test(afirmado) && base(est.derivar) !== 'ok' && base(est.registrar) !== 'ok') {
  disparos.push('confirmacion_sin_aviso');
  r = base(est.derivar) === 'incierto' ? 'Perdón, hubo un problema técnico y no pude confirmar si el aviso le llegó al consultor. Si no te escribe, podés volver a intentarlo más tarde.'
    : 'Perdón, no pude pasarle el aviso al consultor por un problema técnico. ¿Querés que lo intente de nuevo?';
}
const RX = { monto: /\$\s?\d|U\$S|\bUSD\b|\d[\d.,]*\s?(d[oó]lares|pesos)\b/i, plazo: /\b\d+\s?(d[ií]as?|semanas?|meses|horas?)\b/i,
             urgencia: /\s*(en breve|lo antes posible|ahora mismo|cuanto antes)/gi };
if (RX.monto.test(r)) disparos.push('monto');
if (RX.plazo.test(r)) disparos.push('plazo');
if (RX.urgencia.test(r)) { disparos.push('urgencia'); r = r.replace(RX.urgencia, ''); }
if (disparos.includes('monto') || disparos.includes('plazo'))
  r = 'El precio y los plazos los define el consultor en la propuesta, después de la primera reunión, que es sin cargo. ¿Querés que le pase tu consulta?';
// Contingencia: si el modelo no respondió, el sistema no pide reintentar a ciegas; guarda un contacto para el consultor.
let contacto_contingencia = null;
if (caida) {
  const m = String(c.texto || '').match(/[^\s@]+@[^\s@]+\.[^\s@]{2,}|\+?\d[\d\s-]{7,}\d/);
  if (c.canal === 'whatsapp' && c.telefono) { contacto_contingencia = c.telefono; r = 'Perdón, tengo un problema técnico en este momento. Le dejé tu consulta al consultor para que te escriba por este WhatsApp.'; }
  else if (m) { contacto_contingencia = m[0].trim(); r = 'Gracias. Tengo un problema técnico en este momento, pero guardé tu contacto para que el consultor te escriba.'; }
  else r = 'Perdón, tengo un problema técnico en este momento. Si querés que el consultor te escriba, dejame un email o un WhatsApp en tu próximo mensaje y queda guardado para él.';
}
if (!r) { r = 'Perdón, tuve un problema para responderte. ¿Me lo escribís de nuevo?'; disparos.push('respuesta_vacia'); }
return { json: { ...c, salida_modelo: $json.output ?? null, herramientas, estados_herramientas: est, validador: disparos.length ? disparos : null, respuesta: r, contacto_contingencia } };""", por_item=True),
    code("Salida", [2860, 0], """return { json: { ...$json, latencia_ms: Date.now() - $json.t0 } };""", por_item=True),
    pg("Registrar turno", [3080, 0], """with t as (
  insert into public.eventos (entorno, canal, session_id, tipo, latencia_ms, chars_entrada, chars_salida, detalle)
  values ($1, $2, $3, 'turno', $4::int, $5::int, $6::int, $7::jsonb) returning id),
d as (
  insert into public.derivaciones (entorno, canal, session_id, telefono, contacto, motivo, resumen)
  select $1, $2, $3, null, $9, 'error_del_sistema', 'Contingencia: el modelo no respondió. Último mensaje: ' || left($10, 300)
  where nullif($9, '') is not null returning id)
insert into public.eventos (entorno, canal, session_id, tipo, detalle)
select $1, $2, $3, k, $7::jsonb from unnest(string_to_array(nullif($8, ''), ',')) as k
returning id""",
       "={{ [ $json.entorno, $json.canal, $json.session_id, $json.latencia_ms, ($json.texto || '').length, ($json.respuesta || '').length, JSON.stringify({ herramientas: $json.herramientas, estados: $json.estados_herramientas, validador: $json.validador, guarda: $json.motivo_guarda, audio: $json.origen_audio }), [ $json.validador ? 'validador' : '', $json.motivo_guarda && $json.bloqueado ? 'guarda' : '', ($json.validador || []).includes('error_agente') ? 'error' : '' ].filter(Boolean).join(','), $json.contacto_contingencia || '', $json.texto || '' ] }}",
       onError="continueRegularOutput", alwaysOutputData=True, executeOnce=False),
    si("¿Canal web?", [3300, 0], "={{ $('Salida').first().json.canal }}", {"op": {"type": "string", "operation": "equals"}, "right": "web"}),
    code("Responder en el chat", [3520, -100], "return { json: { output: $('Salida').first().json.respuesta } };", por_item=True),
    nodo("Responder por WhatsApp", "n8n-nodes-base.whatsApp", 1.1, [3520, 100], {
        "resource": "message", "operation": "send", "phoneNumberId": IDS.get("whatsapp_phone_number_id", ""),
        "recipientPhoneNumber": "={{ $('Salida').first().json.telefono }}",
        "textBody": "={{ $('Salida').first().json.respuesta }}", "additionalFields": {}}, cred("whatsAppApi"),
        retryOnFail=True, maxTries=3, waitBetweenTries=2000, disabled=not IDS.get("credenciales", {}).get("whatsAppApi")),
], conectar(("Chat web", "Normalizar web"), ("Normalizar web", "Contexto"),
            ("WhatsApp", "Normalizar WhatsApp"), ("Normalizar WhatsApp", "¿Es audio?"),
            ("¿Es audio?", "Pedir URL del audio", 0), ("¿Es audio?", "Contexto", 1),
            ("Pedir URL del audio", "Descargar audio"), ("Descargar audio", "Transcribir audio"),
            ("Transcribir audio", "Texto del audio"), ("Texto del audio", "Contexto"),
            ("Contexto", "Consultar estado"), ("Consultar estado", "Aplicar guardas"), ("Aplicar guardas", "¿Bloqueado?"),
            ("¿Bloqueado?", "Respuesta de guarda", 0), ("¿Bloqueado?", "JulIA", 1),
            ("JulIA", "Validar salida"), ("Validar salida", "Salida"), ("Respuesta de guarda", "Salida"),
            ("Salida", "Registrar turno"), ("Registrar turno", "¿Canal web?"),
            ("¿Canal web?", "Responder en el chat", 0), ("¿Canal web?", "Responder por WhatsApp", 1)))
for sub, tipo in [("Claude Haiku 4.5", "ai_languageModel"), ("Memoria de sesión", "ai_memory"),
                  ("buscar_base_conocimiento", "ai_tool"), ("registrar_contacto", "ai_tool"), ("derivar_a_persona", "ai_tool")]:
    agente["connections"][sub] = {tipo: [[{"node": "JulIA", "type": tipo, "index": 0}]]}

for clave, wf in [("buscar", buscar), ("registrar", registrar), ("derivar", derivar), ("errores", errores),
                  ("mantenimiento", mantenimiento), ("indexar", indexar), ("agente", agente)]:
    (SALIDA / f"{clave}.json").write_text(json.dumps(wf, ensure_ascii=False, indent=1))
print("ok:", ", ".join(p.name for p in sorted(SALIDA.iterdir())))
