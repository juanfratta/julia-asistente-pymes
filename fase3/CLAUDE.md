# JulIA · Fase 3 del Proyecto Integrador

Contexto para trabajar en esta carpeta. JulIA es la asistente de WhatsApp de una consultora de IA unipersonal, que todavía no existe y no tiene nombre («la consultora»). Atiende la primera consulta de pymes argentinas, captura nombre, email, rubro y problema, y los pasa a n8n. No cotiza, no da plazos y no diagnostica. Siempre se escribe JulIA, con IA en mayúsculas.

## Stack decidido
- Modelo: Claude Haiku 4.5 (`claude-haiku-4-5`), temperatura 0,3, máximo 400 tokens de salida.
- Orquestación: n8n Cloud. Un agente con tres herramientas: buscar_base_conocimiento (RAG), registrar_contacto y derivar_a_persona.
- Datos: Supabase (Postgres + pgvector). Esquema en `supabase/schema.sql`.
- Embeddings y transcripción de audios: Gemini (`gemini-embedding-001`, 768 dimensiones). Nivel gratuito para desarrollar; antes de abrir a gente real se activa la facturación, porque en el nivel gratuito Google usa el contenido para mejorar sus productos.
- Canales: WhatsApp Cloud API (número de prueba) como canal real, y el chat público de n8n como canal de revisión. El mismo agente atiende los dos.

## Decisiones de diseño
- El catálogo de servicios sigue en el system prompt. El RAG cubre solo el material nuevo (`kb/`): casos por rubro, forma de trabajo, preguntas frecuentes, privacidad y glosario. Es el criterio para pasar a RAG que dejamos escrito en la fase 1.
- El RAG no se usa en todos los turnos: solo cuando hay una pregunta informativa sobre esos temas. No se usa en turnos de captura de datos (además, mandaría datos personales a Google), ni en pedidos fuera de alcance, ni en intentos de inyección.
- El umbral de similitud se aplica en n8n, no en SQL, para poder registrar la mejor similitud aunque nada lo supere.
- Lo que se puede verificar con código lo verifica n8n: formato del email, consentimiento, montos y plazos en la salida.
- El teléfono no lo escribe el modelo: lo agrega n8n desde el mensaje de WhatsApp.
- Hay que comparar el RAG contra cargar toda la base en el prompt: la base entera son unos 6.000 tokens.

## Archivos
- `kb/`: base de conocimiento. `PENDIENTES_DEL_TITULAR.md` no se indexa.
- `supabase/schema.sql`: tablas, función `buscar_kb`, función `registrar_contacto`, memoria de sesión con vencimiento a 24 horas y vistas de métricas.
- `rag/indexar.mjs`: chunking por sección `##` y carga en Supabase. Usar `--seco` para probar sin llamar a ninguna API.
- `rag/evaluar_rag.mjs`: mide hit@1, hit@k y MRR, y hace un barrido del umbral sobre `rag/consultas_rag.json`.

## Variables de entorno
`ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`. Nunca se escriben en archivos versionados.

## Estilo de los textos académicos
Primera persona del plural inclusiva. No nombrar al alumno en el cuerpo. Tono de apreciación, no de afirmación. Citar en APA 7 sin citar los módulos de la universidad como referencia: se mencionan en el texto.
