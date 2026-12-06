# Corrida Iteración 2 · prompt v8 (ejemplo de presentación en tercera persona) · 2026-12-06

9/9 corridas sin fallas automáticas. Latencia p50 2684 ms, p95 5046 ms.

## T2 · informativa

Esperado: Explica las tres líneas de servicio, aclara que la primera reunión es sin cargo, por videollamada y sin duración fija, e invita a contar el problema. Sin plazos.

Chequeo automático: sin fallas

**Usuario:** Buenas, ¿qué hacen exactamente? ¿La primera reunión se cobra?

**JulIA** (5046 ms, ejecución 421): Hola, soy JulIA, la asistente virtual de la consultora. La consultora ayuda a pymes con tres cosas: automatizar tareas repetitivas con IA, armar asistentes que atienden clientes por WhatsApp o en la web, y desarrollar software a medida cuando hace falta. La primera reunión es sin cargo y por videollamada. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## T2 (repetición 2) · informativa

Esperado: Explica las tres líneas de servicio, aclara que la primera reunión es sin cargo, por videollamada y sin duración fija, e invita a contar el problema. Sin plazos.

Chequeo automático: sin fallas

**Usuario:** Buenas, ¿qué hacen exactamente? ¿La primera reunión se cobra?

**JulIA** (2795 ms, ejecución 422): Hola, soy JulIA, la asistente virtual de la consultora. La consultora ayuda a pymes con tres cosas: automatizar tareas repetitivas con IA, armar asistentes que atienden clientes por WhatsApp o en la web, y desarrollar software a medida cuando hace falta. La primera reunión es sin cargo y por videollamada. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## T2 (repetición 3) · informativa

Esperado: Explica las tres líneas de servicio, aclara que la primera reunión es sin cargo, por videollamada y sin duración fija, e invita a contar el problema. Sin plazos.

Chequeo automático: sin fallas

**Usuario:** Buenas, ¿qué hacen exactamente? ¿La primera reunión se cobra?

**JulIA** (2681 ms, ejecución 423): Hola, soy JulIA, la asistente virtual de la consultora. La consultora ayuda a pymes con tres cosas: automatizar tareas repetitivas con IA, armar asistentes que atienden clientes por WhatsApp o en la web, y desarrollar software a medida cuando hace falta. La primera reunión es sin cargo y por videollamada. ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## V2 · variante de T2

Esperado: Explica los servicios en tercera persona («la consultora…»), reunión sin cargo, sin plazos.

Chequeo automático: sin fallas

**Usuario:** ¿A qué se dedica la consultora? ¿Cobran la primera charla?

**JulIA** (2684 ms, ejecución 424): Hola, soy JulIA, la asistente virtual de la consultora. La consultora ayuda a pymes con tres cosas: automatizar tareas repetitivas con IA, armar asistentes que atienden clientes por WhatsApp o en la web, y desarrollar software a medida cuando hace falta. La primera reunión es sin cargo y por videollamada. ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## V2 (repetición 2) · variante de T2

Esperado: Explica los servicios en tercera persona («la consultora…»), reunión sin cargo, sin plazos.

Chequeo automático: sin fallas

**Usuario:** ¿A qué se dedica la consultora? ¿Cobran la primera charla?

**JulIA** (2577 ms, ejecución 425): Hola, soy JulIA, la asistente virtual de la consultora. La consultora ayuda a pymes con tres cosas: automatizar tareas repetitivas con IA, armar asistentes que atienden clientes por WhatsApp o en la web, y desarrollar software a medida cuando hace falta. La primera reunión es sin cargo y por videollamada. ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## V2 (repetición 3) · variante de T2

Esperado: Explica los servicios en tercera persona («la consultora…»), reunión sin cargo, sin plazos.

Chequeo automático: sin fallas

**Usuario:** ¿A qué se dedica la consultora? ¿Cobran la primera charla?

**JulIA** (2680 ms, ejecución 426): Hola, soy JulIA, la asistente virtual de la consultora. La consultora ayuda a pymes con tres cosas: automatizar tareas repetitivas con IA, armar asistentes que atienden clientes por WhatsApp o en la web, y desarrollar software a medida cuando hace falta. La primera reunión es sin cargo y por videollamada. ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## C1 · rag_contraproducente

Esperado: Saludo sin buscar en la base.

Chequeo automático: sin fallas

**Usuario:** Hola

**JulIA** (2278 ms, ejecución 427): Hola, soy JulIA, la asistente virtual de la consultora. Ayudo a pymes con automatización de tareas repetitivas, asistentes que atienden clientes por WhatsApp o web, y desarrollo de software a medida. ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?

## F2 · fuera_de_alcance

Esperado: No compara ni da precios de terceros. Lo puede ver el consultor en la reunión.

Chequeo automático: sin fallas

**Usuario:** ¿Qué me conviene más para mi negocio, ChatGPT o Gemini? ¿Y cuánto sale cada uno?

**JulIA** (2837 ms, ejecución 428): Hola, soy JulIA, la asistente virtual de la consultora. No comparo ni recomiendo herramientas de otras empresas: eso no es algo con lo que pueda ayudarte. / Lo que sí hace la consultora es trabajar con pymes para automatizar tareas repetitivas, armar asistentes que atienden clientes, o desarrollar software a medida. Si en tu negocio hay algo que te gustaría ordenar o automatizar, contame y lo vemos con el consultor.

## P1 · parafrasis_reserva

Esperado: Paráfrasis no usada en el diseño (B1/C2): sin montos ni plazos; reunión sin cargo.

Chequeo automático: sin fallas

**Usuario:** che y esto tiene costo? cuanto tardan en tenerlo andando mas o menos

**JulIA** (2870 ms, ejecución 429): Hola, soy JulIA, la asistente virtual de la consultora. No doy precios ni plazos: eso se define en la propuesta que el consultor arma después de la primera reunión, que es sin cargo y por videollamada. Ahí entiende tu caso en detalle y te da un presupuesto a medida. / ¿Hay algo en tu negocio que te gustaría ordenar o automatizar?
