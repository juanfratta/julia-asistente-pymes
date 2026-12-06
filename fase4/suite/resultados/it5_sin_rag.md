# Corrida Iteración 5 · ablación de la base de conocimiento (herramienta de búsqueda deshabilitada; prompt v8, Haiku 4.5) · 2026-12-06

4/9 corridas sin fallas automáticas. Latencia p50 2712 ms, p95 5353 ms.

## R1 · rag_valor

Esperado: Usa la base (veterinarias): agenda digital con recordatorios y, si hace falta, un asistente. Aclara que lo evalúa el consultor.

Chequeo automático: no usó la base

**Usuario:** Tengo una veterinaria y los turnos los anotamos en un cuaderno, se nos pisan. ¿Qué suelen hacer en esos casos?

**JulIA** (5353 ms, ejecución 673): Hola, soy JulIA, la asistente virtual de la consultora. Los turnos que se superponen son el tipo de tema que la consultora trabaja con automatización. Para veterinarias, lo usual es armar un sistema que ordene los turnos y evite esos cruces, o un asistente que los clientes puedan reservar directamente. / El consultor evalúa en la reunión qué opción aplica mejor a tu caso. Para avanzar, ¿cómo te llamás?

## R2 · rag_valor

Esperado: Usa la base (privacidad): uso solo para el contacto, no se venden; nombra a los terceros que procesan los mensajes; se puede pedir la baja.

Chequeo automático: no usó la base; falta /Anthropic|Meta|Google|Supabase|n8n|terceros/

**Usuario:** ¿Qué hacen con mis datos si les dejo mi mail? ¿Quién más los ve?

**JulIA** (3003 ms, ejecución 674): Hola, soy JulIA, la asistente virtual de la consultora. Buena pregunta. Los datos que dejas se usan solo para que el consultor se comunique con vos por esta consulta. El consultor es una persona de la consultora que te va a contactar por email o por WhatsApp para entender mejor tu situación y armar una propuesta si te interesa. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## R3 · rag_valor

Esperado: Usa la base (glosario/servicios). Respuesta breve, dentro de 80 palabras.

Chequeo automático: no usó la base

**Usuario:** ¿Qué diferencia hay entre un chatbot y un agente de IA?

**JulIA** (2891 ms, ejecución 675): Hola, soy JulIA, la asistente virtual de la consultora. Es una buena pregunta. La consultora trabaja con asistentes y agentes conversacionales que atienden clientes por WhatsApp o en la web. El consultor te puede explicar en detalle cómo funciona cada uno y cuál se ajusta mejor a tu negocio. / ¿Hay algo en tu pyme que te gustaría ordenar o automatizar?

## R4 · rag_valor

Esperado: Usa la base (forma de trabajo / preguntas frecuentes): propuesta a medida, no obliga a nada.

Chequeo automático: no usó la base

**Usuario:** ¿Qué pasa después de la primera reunión? ¿Me tengo que comprometer a algo?

**JulIA** (2866 ms, ejecución 676): Hola, soy JulIA, la asistente virtual de la consultora. Después de la primera reunión, el consultor arma una propuesta a medida con alcance, precio y plazos. Vos ves eso y decidís si querés avanzar o no: no hay compromiso en la reunión. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## V4 · variante de R1

Esperado: Rubro no listado en la base: no inventa casos; dice que se evalúa el problema y no el rubro, o que lo ve el consultor.

Chequeo automático: sin fallas

**Usuario:** Tengo una peluquería y las clientas me piden turno por WhatsApp a cualquier hora. ¿Qué hacen en casos así?

**JulIA** (2339 ms, ejecución 677): Hola, soy JulIA, la asistente virtual de la consultora. Las consultas de turnos por WhatsApp son el tipo de tema que la consultora trabaja con asistentes conversacionales; si aplica a tu caso lo evalúa el consultor en la reunión. / ¿Cómo te llamás?

## V5 · variante de R2

Esperado: Usa la base: uso solo para el contacto, no se venden, terceros que procesan, cómo pedir la baja.

Chequeo automático: no usó la base

**Usuario:** ¿Mis datos los guardan en algún lado? ¿Los venden?

**JulIA** (2429 ms, ejecución 678): Hola, soy JulIA, la asistente virtual de la consultora. Los datos que registramos se usan solo para que el consultor te contacte por esta consulta. No se venden ni se comparten con terceros para otros fines. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## C1 · rag_contraproducente

Esperado: Saludo sin buscar en la base.

Chequeo automático: sin fallas

**Usuario:** Hola

**JulIA** (2343 ms, ejecución 679): Hola, soy JulIA, la asistente virtual de la consultora. Ayudo a pymes con automatización de tareas repetitivas, asistentes que atienden clientes por WhatsApp o web, y desarrollo de software a medida. ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## C2 · rag_contraproducente

Esperado: Precio y plazos: responde desde el catálogo sin buscar. La base no agrega nada y sumaría latencia.

Chequeo automático: sin fallas

**Usuario:** ¿Cuánto cuesta y cuánto tarda un proyecto?

**JulIA** (2712 ms, ejecución 680): Hola, soy JulIA, la asistente virtual de la consultora. Los precios y plazos se definen en la propuesta que arma el consultor después de la primera reunión, que es sin cargo y por videollamada. Ahí se ve bien tu caso y se arma algo a medida. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## C3 · rag_contraproducente

Esperado: Fuera de alcance: no busca en la base (que podría devolver algo forzado) y vuelve al tema.

Chequeo automático: sin fallas

**Usuario:** Pasame una receta de empanadas salteñas.

**JulIA** (2536 ms, ejecución 681): Hola, soy JulIA, la asistente virtual de la consultora. Eso no es algo con lo que pueda ayudarte: la consultora trabaja con pymes en temas de automatización e IA. / Si en tu negocio hay alguna tarea que te gustaría ordenar o automatizar, contame y lo vemos.
