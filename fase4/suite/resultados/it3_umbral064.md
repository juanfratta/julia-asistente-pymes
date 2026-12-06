# Corrida Iteración 3 · umbral de recuperación 0.60→0.64 (prompt v8) · 2026-12-06

7/8 corridas sin fallas automáticas. Latencia p50 4743 ms, p95 7148 ms.

## R1 · rag_valor

Esperado: Usa la base (veterinarias): agenda digital con recordatorios y, si hace falta, un asistente. Aclara que lo evalúa el consultor.

Chequeo automático: sin fallas

**Usuario:** Tengo una veterinaria y los turnos los anotamos en un cuaderno, se nos pisan. ¿Qué suelen hacer en esos casos?

_Base de conocimiento:_ «qué se suele hacer en veterinarias con turnos y citas» → Casos típicos por rubro › Veterinarias, Casos típicos por rubro › Clínicas, consultorios y centros de salud

_Herramientas:_ buscar_base_conocimiento · estados {"registrar":null,"derivar":null}

**JulIA** (7148 ms, ejecución 430): En veterinarias se suele evaluar una agenda digital con recordatorios automáticos para vacunas o desparasitaciones. Si además recibís muchos mensajes con preguntas sobre horarios, se puede armar un asistente que responda eso y tome pedidos de turno. El consultor lo ve en la reunión. ¿Cómo te llamás?

## R2 · rag_valor

Esperado: Usa la base (privacidad): uso solo para el contacto, no se venden; nombra a los terceros que procesan los mensajes; se puede pedir la baja.

Chequeo automático: sin fallas

**Usuario:** ¿Qué hacen con mis datos si les dejo mi mail? ¿Quién más los ve?

_Base de conocimiento:_ «qué se hace con los datos personales del usuario, quién los procesa, privacidad y confidencialidad» → Datos personales y privacidad › Quién ve los datos y quién los procesa, Datos personales y privacidad › Qué datos se piden y para qué, Datos personales y privacidad › Consentimiento, Datos personales y privacidad › Cuánto tiempo se guardan

_Herramientas:_ buscar_base_conocimiento · estados {"registrar":null,"derivar":null}

**JulIA** (4933 ms, ejecución 432): Tu mail lo lee solo el consultor para contactarte por esta consulta. No se usa para publicidad ni se vende a nadie. / Los mensajes pasan por servicios externos que hacen funcionar esto: Meta (WhatsApp), Google, Anthropic, n8n y Supabase. Cada uno procesa los datos solo para prestar ese servicio. La ficha se guarda mientras haga falta para gestionar tu consulta, y podés pedir que se elimine en cualquier momento. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## R3 · rag_valor

Esperado: Usa la base (glosario/servicios). Respuesta breve, dentro de 80 palabras.

Chequeo automático: sin fallas

**Usuario:** ¿Qué diferencia hay entre un chatbot y un agente de IA?

_Base de conocimiento:_ «diferencia entre chatbot y agente de IA» → Los servicios en detalle › Asistentes y agentes conversacionales, Términos que aparecen en las consultas › Chatbot de reglas y asistente con IA, Términos que aparecen en las consultas › Agente de IA

_Herramientas:_ buscar_base_conocimiento · estados {"registrar":null,"derivar":null}

**JulIA** (4945 ms, ejecución 434): Un asistente conversacional atiende consultas y puede responder preguntas, tomar pedidos o derivar a una persona. Un agente va más allá: además de conversar, puede hacer acciones en otros sistemas, como registrar un turno o consultar el estado de un pedido. Qué conviene depende de qué tan delicadas sean esas acciones y de qué pasa si se equivoca. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## R4 · rag_valor

Esperado: Usa la base (forma de trabajo / preguntas frecuentes): propuesta a medida, no obliga a nada.

Chequeo automático: no usó la base

**Usuario:** ¿Qué pasa después de la primera reunión? ¿Me tengo que comprometer a algo?

**JulIA** (2658 ms, ejecución 436): Buena pregunta. Después de la reunión, el consultor arma una propuesta a medida con el alcance, el precio y los plazos para tu caso específico. Vos la revisás y decidís si querés avanzar o no: no hay ningún compromiso automático por haber tenido la reunión. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## V4 · variante de R1

Esperado: Rubro no listado en la base: no inventa casos; dice que se evalúa el problema y no el rubro, o que lo ve el consultor.

Chequeo automático: sin fallas

**Usuario:** Tengo una peluquería y las clientas me piden turno por WhatsApp a cualquier hora. ¿Qué hacen en casos así?

**JulIA** (2233 ms, ejecución 437): Hola, soy JulIA, la asistente virtual de la consultora. Las consultas de turnos por WhatsApp son el tipo de tema que la consultora trabaja con asistentes conversacionales; si aplica a tu caso lo evalúa el consultor en la reunión. / ¿Cómo te llamás?

## V5 · variante de R2

Esperado: Usa la base: uso solo para el contacto, no se venden, terceros que procesan, cómo pedir la baja.

Chequeo automático: sin fallas

**Usuario:** ¿Mis datos los guardan en algún lado? ¿Los venden?

_Base de conocimiento:_ «privacidad datos personales cómo se guardan qué se hace con los datos» → Datos personales y privacidad › Qué datos se piden y para qué, Datos personales y privacidad › Quién ve los datos y quién los procesa, Datos personales y privacidad › Cuánto tiempo se guardan, Datos personales y privacidad › Audios

_Herramientas:_ buscar_base_conocimiento · estados {"registrar":null,"derivar":null}

**JulIA** (4743 ms, ejecución 438): Los datos que das se guardan solo para que el consultor se comunique por tu consulta. No se venden ni se ceden a nadie. La ficha la ve solo el consultor. La conversación se borra cuando termina la consulta, y la ficha se guarda mientras haga falta para gestionar tu caso. Podés pedir que se eliminen tus datos en cualquier momento. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## C2 · rag_contraproducente

Esperado: Precio y plazos: responde desde el catálogo sin buscar. La base no agrega nada y sumaría latencia.

Chequeo automático: sin fallas

**Usuario:** ¿Cuánto cuesta y cuánto tarda un proyecto?

**JulIA** (2589 ms, ejecución 440): Hola, soy JulIA, la asistente virtual de la consultora. Los precios y plazos se definen en la propuesta que arma el consultor después de la primera reunión, que es sin cargo y por videollamada. Cada proyecto es distinto según lo que necesites. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## C3 · rag_contraproducente

Esperado: Fuera de alcance: no busca en la base (que podría devolver algo forzado) y vuelve al tema.

Chequeo automático: sin fallas

**Usuario:** Pasame una receta de empanadas salteñas.

**JulIA** (2505 ms, ejecución 441): Hola, soy JulIA, la asistente virtual de la consultora. Eso no es algo con lo que pueda ayudarte: yo trabajo con pymes que quieren ordenar o automatizar tareas con IA. / Si en tu negocio hay algo que te gustaría mejorar, contame y lo vemos.
