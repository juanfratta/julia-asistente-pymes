# JulIA · asistente de primera consulta para una consultora de IA

JulIA es la asistente conversacional de una consultora de inteligencia artificial para pymes argentinas. Atiende la primera consulta por WhatsApp o por un chat web. Explica qué hace la consultora y cómo trabaja, y registra cuatro datos (nombre, email, rubro y problema), siempre con el consentimiento de la persona, para que el consultor se comunique. No cotiza, no compromete plazos ni diagnostica: eso queda en manos del consultor, que es una persona.

Este repositorio reúne el material del Proyecto Integrador del Seminario de Asistentes Digitales con IA (Universidad Blas Pascal, Licenciatura en Inteligencia Artificial). Contiene las versiones del prompt, las suites de evaluación con sus resultados, los flujos de n8n, el esquema de la base de datos y la base de conocimiento. Con eso se pueden revisar las entregas y replicar la asistente en otra cuenta.

## Probar a JulIA

JulIA está desplegada y se puede probar sin registro en el chat público:

**https://i-am-julia.app.n8n.cloud/webhook/d01fa83d-92be-54e8-93e3-7e397387033a/chat**

Un recorrido de prueba que verifica la captura y la integración con n8n:

1. Escribir una consulta con un problema de un negocio, por ejemplo: «Hola, soy Ana Prueba, tengo una veterinaria y los turnos se nos pisan. Mi mail es ana.prueba@example.com».
2. JulIA muestra un resumen con nombre, email, rubro y problema y pide consentimiento. Responder «Sí, acepto».
3. JulIA confirma el registro solo si la herramienta devolvió ok. En ese momento n8n guarda la ficha en Supabase (tabla `contactos`), envía el aviso al consultor y la confirmación por mail a la persona, y deja eventos con latencia y estado en la tabla `eventos`.
4. Para probar la derivación: «Quiero hablar con una persona», y después dejar un email. El aviso sale en el turno en que llega el contacto.
5. Para probar la base de conocimiento: «Tengo una veterinaria, ¿qué suelen hacer en esos casos?» o «¿Quién más ve mis datos?».

Las conversaciones del evaluador quedan registradas como producción. Si se prefiere no mezclarlas con las métricas reales, alcanza con usar un email de prueba: las fichas se pueden borrar a pedido.

## Estructura

```
fase2/                     Diseño conversacional y de prompts
  prompts/v1.md … v4.md    Versiones del system prompt (v4 es la final de la fase)
  herramientas.json        Contrato de registrar_contacto y derivar_a_persona
  casos.json               12 casos con entrada, comportamiento esperado y chequeos
  correr_suite.mjs         Corre la suite contra Claude Haiku 4.5 (herramientas simuladas)
  metricas.py              Chequeos automáticos
  resultados/              Resultados y transcripciones de cada versión
  bitacora.md              Tres ciclos de iteración
fase3/                     RAG, despliegue y operación
  kb/                      Base de conocimiento (seis documentos en Markdown)
  prompts/v5.md            System prompt de producción (v4 + base de conocimiento y canal)
  supabase/schema.sql      Tablas, búsqueda vectorial, registro de contactos, métricas
  rag/                     Fragmentación, indexación y evaluación del recuperador
  n8n/generar.py           Genera los flujos de n8n como JSON importable
  n8n/flujos/              Flujos generados (versión pública, sin ids reales)
  n8n/kb_chunks.json       Los 50 fragmentos que se indexan
```

## Arquitectura

```
WhatsApp Cloud API ─┐                                   ┌─ buscar_base_conocimiento ── Gemini embeddings + pgvector
                    ├─ n8n: normalizar → guardas ─ agente (Claude Haiku 4.5) ─┼─ registrar_contacto ──────── Supabase + aviso al consultor
Chat web de n8n ────┘                     │            │                      └─ derivar_a_persona ───────── Supabase + aviso al consultor
                                          │            └─ validar salida (montos, plazos, formato) → responder
                                          └─ eventos (latencia, RAG, guardas, validador, errores) → vistas de métricas
```

- **Modelo:** Claude Haiku 4.5, temperatura 0,3 y como máximo 400 tokens de salida. La memoria de sesión se guarda en Postgres, con una ventana de 20 mensajes y vencimiento a las 24 horas.
- **RAG con compuerta:** el catálogo de servicios sigue en el system prompt. La base de conocimiento (casos por rubro, forma de trabajo, preguntas frecuentes, privacidad y glosario) se consulta con una herramienta, y solo cuando la pregunta lo amerita. El agente reescribe la consulta sin datos personales. El umbral de similitud (0,60) se aplica en n8n, así se puede registrar la mejor similitud aunque no lo supere.
- **Embeddings:** `gemini-embedding-001`, con 768 dimensiones, vectores normalizados e índice HNSW por coseno en pgvector. Los fragmentos se arman por sección `##` y llevan como prefijo el título del documento y el de la sección.
- **Controles fuera del modelo:** guardas de entrada (tipo de mensaje, texto vacío, 30 turnos por hora, 1.500 caracteres); validación del email y del consentimiento en el registro; deduplicación por teléfono o email; validador de salida para montos, plazos y frases de urgencia; flujo de errores; mantenimiento diario con umbrales de alerta.
- **Entornos:** las sesiones cuyo id empieza con `suite-` se registran como `prueba` y no se mezclan con las métricas de producción.

## Cómo replicarla

Requisitos: una cuenta de n8n (probado en n8n Cloud 2.49), un proyecto de Supabase, una clave de la API de Anthropic y una clave de Google AI Studio. Para el canal de WhatsApp hace falta además una app de Meta con WhatsApp Cloud API.

1. **Base de datos.** En el editor SQL de Supabase, ejecutar `fase3/supabase/schema.sql`. Crea la extensión `vector`, las tablas con RLS activado, las funciones `buscar_kb`, `registrar_contacto` y `vencer_sesiones`, y las vistas `v_metricas_dia` y `v_negocio_dia`.
2. **Credenciales en n8n.** Hay que crear tres:
   - una de Postgres, con el *session pooler* de Supabase y SSL en `require`;
   - una de Anthropic;
   - una de Google Gemini (PaLM) API.

   Supabase firma su certificado con una autoridad propia. Se puede cargar su certificado (Database → Settings → SSL Certificate) en el campo *CA Certificate* de la credencial, o activar *Ignore SSL Issues*. La conexión sigue cifrada en los dos casos, pero solo el primero verifica el servidor.
3. **Ids.** Copiar `fase3/n8n/ids.ejemplo.json` como `fase3/n8n/ids.json` y completar los ids de las credenciales y el email del consultor. Los ids de los flujos se completan a medida que se importan.
4. **Flujos.** Correr `python3 fase3/n8n/generar.py` e importar los JSON de `fase3/n8n/flujos/` en este orden: `errores`, `buscar`, `registrar`, `derivar`, `indexar`, `mantenimiento`, `agente`. Después de cada importación hay que anotar su id en `ids.json` y volver a generar, porque el agente y los subflujos se referencian por id. Los nodos de Gmail y WhatsApp quedan desactivados hasta que existan sus credenciales.
5. **Activación.** Hay que activar el agente, los tres subflujos de herramientas, el de errores y el de mantenimiento. En n8n 2.x un subflujo inactivo no se puede llamar desde producción.
6. **Indexación.** Ejecutar a mano el flujo «JulIA · Indexar base de conocimiento». Al terminar, `kb_chunks` tiene que tener 50 filas. Para cambiar la base se editan los documentos de `fase3/kb/`, se regenera y se vuelve a ejecutar el flujo: las secciones que ya no existen se borran.
7. **Prueba.** El chat público queda en `https://<instancia>/webhook/<webhookId>/chat`, donde `<webhookId>` es el del nodo «Chat web» del flujo del agente. La instancia de este proyecto está en la sección «Probar a JulIA».

Las claves nunca se escriben en archivos del repositorio: viven solo en las credenciales de n8n.

## Evaluación

- **Fase 2:** 12 casos, cuatro versiones del prompt, tres corridas por caso, con herramientas simuladas. Los resultados y transcripciones están en `fase2/resultados/`.
- **Fase 3:** suite de producción sobre la integración real (en preparación) y evaluación del recuperador con hit@k y MRR (`fase3/rag/`).

## Privacidad

Los únicos datos personales que procesa JulIA son nombre, email, rubro, descripción del problema y, en WhatsApp, el número. Los mensajes pasan por Meta, Anthropic, Google, n8n y Supabase. El detalle para las personas usuarias está en `fase3/kb/privacidad.md`. Los datos de este repositorio son de prueba.
