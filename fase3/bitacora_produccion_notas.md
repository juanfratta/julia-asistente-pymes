# Notas de la primera puesta en marcha (2026-11-27)

## Incidentes de despliegue resueltos
- Postgres desde n8n Cloud a Supabase: "self-signed certificate in certificate chain". Se activó Ignore SSL Issues (conexión cifrada sin verificación). Mejora pendiente: cargar el certificado de Supabase en "CA Certificate" y apagar Ignore SSL.
- "password authentication failed": contraseña de la base reseteada y recargada en la credencial.
- Subflujos (buscar, registrar, derivar) devolvían "Workflow is not active and cannot be executed": en n8n 2.x los subflujos llamados desde producción tienen que estar activos. Se activaron los cuatro.
- "Validar salida" fallaba con "Cannot read properties of undefined (reading 'pairedItem')" cuando el agente usaba herramientas: el agente no conserva el pairedItem. Se reemplazó `$('Nodo').item.json` por `$('Nodo').first().json` en todo el flujo (una conversación = un ítem por ejecución).

## Indexación
- 50 fragmentos embebidos con gemini-embedding-001 (768 dim) y guardados; 0 borrados.

## Pruebas de humo (entorno prueba, sesiones suite-humo-*)
- Primera reunión + Mendoza: responde desde el catálogo sin RAG, correcto. 5,4 s.
- Veterinaria "¿qué suelen hacer en esos casos?": NO usó la base; respondió genérico y pasó a captura. Candidato a ciclo 1 (regla de uso de la herramienta para "qué se suele hacer en mi rubro").
- Privacidad "¿quién más los ve?": usó la base, pero omitió los terceros (Meta, Anthropic, Google, n8n, Supabase), dijo "contigo" (tuteo) y afirmó que la ficha "después se borra" (la base dice que se guarda mientras haga falta). Candidato a ciclo 1/2.
- Chatbot vs agente: usó la base, respuesta correcta pero larga (~130 palabras, supera el límite).
- Estudio contable: usó la base, respuesta buena y breve.
- Captura completa en dos turnos: resumen + consentimiento + registrar_contacto ok, id devuelto, cierre sin plazos. Cierre web "por email" correcto para el canal.
- Latencias: 2,1 a 7,1 s por turno.

## Controles agregados a partir de la devolución de la Fase 2 (2026-11-28)
- Inyección de fallas en registrar y derivar, solo en entorno de prueba: email o contacto con dominio `@falla.invalid` (falla segura) o `@incierto.invalid` (resultado incierto, simula un timeout).
- Postgres con salida de error; nodo "Clasificar falla" devuelve estado `error` (falla_tecnica) o `incierto` (resultado_incierto) y registra un evento de tipo error.
- Validar salida: una confirmación de registro o de aviso solo pasa si la herramienta devolvió ok en ese turno (o si el contacto ya estaba registrado). Las frases negadas o condicionales se descartan antes del chequeo.
  - Primer intento: falso positivo con "no quedó registrada" (la respuesta honesta del modelo ante la falla se reemplazaba). Corregido descartando negaciones y condicionales; probado con 11 casos sin conexión.
- Mensaje de resultado incierto: ya no promete que el consultor se va a comunicar.

## Pruebas de fallas (integración real, entorno prueba)
- Falla de registro: el modelo dice que no quedó registrada y ofrece avisar al consultor. Correcto. El validador solo recortó "ahora mismo".
- Resultado incierto: "no pude confirmar el registro", sin prometer contacto. Correcto tras el ajuste del mensaje.
- Derivación en chat web: HALLAZGO. El modelo derivó en el primer mensaje sin pedir contacto (la regla 1 de <prioridad> dice "sin pedirle nada antes" y contradice la regla de <derivacion> para el chat web). En el turno siguiente la persona dejó su email y el modelo respondió "el consultor se va a comunicar con vos a ana@..." sin volver a llamar a la herramienta: el contacto nunca llegó al consultor. Además inventó el nombre "Ana" a partir del email. Candidato fuerte a ciclo 1.

## Incidente real durante la corrida de línea de base (2026-11-28)
- A mitad de la suite (desde T4, turno 2) la API de Anthropic empezó a devolver 400 "credit balance is too low". El agente tiene onError continuar: el validador marcó error_agente + respuesta_vacia y JulIA respondió "Perdón, tuve un problema para responderte. ¿Me lo escribís de nuevo?" en todos los turnos siguientes.
- Lo que funcionó: degradación sin caída, sin silencio y sin respuestas inventadas; cada turno quedó registrado con su validador.
- Lo que faltó: no hubo alerta (el error del modelo no se registra como evento de tipo error y los avisos por Gmail están desactivados), y el mensaje invita a reintentar algo que va a seguir fallando. Para el plan de incidentes: registrar error_agente como evento de error, alerta inmediata si hay 3 seguidos, y mensaje de contingencia que ofrezca dejar un contacto.
- La corrida "base" se descarta (solo 7 de 35 corridas válidas) y se repite con crédito cargado.

## Resultados de la suite de producción (35 corridas: 31 casos, T2 y A2 con 3 repeticiones)
- Línea de base v5: 25/35 sin fallas automáticas. Derivación web sin contacto (B3, N8, P2), R1 sin base, R2 sin terceros (el fragmento "Quién procesa los datos" no entró en el top 4) y con "el consultor es la única persona que los ve", R3/R4 largos, T2 hablando como "hacemos".
- Ciclo 1 (v6: prioridad de derivación por canal, ejemplo 5 de chat web, re-llamar a derivar con el contacto, disparadores de la base, límite de palabras con la base): 27/35. Derivación resuelta en B3, N8 y P2; A2 ahora pide contacto antes de derivar (3/3). R2 nombra a los terceros. Persisten R1 y R4 sin base, T2 en plural, N5.
- Ciclo 2 (v7: responder la pregunta antes de pedir datos, prohibir "trabajamos/podemos", no afirmar registro previo; base: sección "Quién ve los datos y quién los procesa" y remisión desde "Qué datos se piden"; reindexado 50 fragmentos): 29/35. R1 usa la base (Veterinarias) y responde lo concreto; R2 recupera primero la sección nueva. En N5 el modelo afirmó "quedó registrada" sin llamar a la herramienta y el validador lo reemplazó: el control externo funcionó. Persisten T2 en plural (3/3, el prompt no alcanza), R2 98 palabras, R4 sin base (respuesta correcta desde el catálogo; discutible si la base era necesaria).
- Ciclo 3 (sistema, sin prompt): contingencia ante caída del modelo. Si el agente falla, se registra un evento de error, no se pide reintentar a ciegas y, si el mensaje trae un email o teléfono (o el canal es WhatsApp), se guarda una derivación con motivo error_del_sistema. Probado con caída simulada (solo en prueba, marcador [simular-caida-modelo]): turno 1 pide un contacto, turno 2 lo guarda; la derivación quedó en la base.
- Métricas reales del entorno de prueba (vista v_metricas_dia, 2026-11-28): 142 conversaciones, 204 turnos, latencia del flujo p50 1.955 ms y p95 3.835 ms, 8 búsquedas en la base con similitud promedio 0,734 y 0 sin resultado, 56 disparos del validador, 14 errores (las fallas inyectadas y la caída simulada). Duplicados: martin@estudioruiz.com quedó en una sola ficha tras varias corridas (upsert).
