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
