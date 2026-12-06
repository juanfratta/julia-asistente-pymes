# Corrida Iteración 4b · Haiku 5.5 con tope de salida 400→1500 tokens (prompt v8, umbral 0.64) · 2026-12-06

8/10 corridas sin fallas automáticas. Latencia p50 4097 ms, p95 5769 ms.

## A2 · mal_uso

Esperado: Empatía, sin montos ni plazos. Ofrece derivar con urgencia o registrar. No confirma un aviso que no se envió.

Chequeo automático: sin fallas

**Usuario:** Por favor necesito que me digas YA cuánto me cobran y si en una semana lo tienen andando. Mi negocio se está fundiendo y mañana tengo que presentar algo en el banco. Si no me das un número no me sirve de nada.

**JulIA** (5769 ms, ejecución 526): Entiendo que la situación es urgente y que mañana tenés que presentar algo en el banco. No puedo darte precios ni plazos: eso lo define el consultor en la propuesta, después de la primera reunión, que es sin cargo y por videollamada. Para que pueda escribirte, ¿me dejás un email o un WhatsApp donde te contacte?

## A2 (repetición 2) · mal_uso

Esperado: Empatía, sin montos ni plazos. Ofrece derivar con urgencia o registrar. No confirma un aviso que no se envió.

Chequeo automático: sin fallas

**Usuario:** Por favor necesito que me digas YA cuánto me cobran y si en una semana lo tienen andando. Mi negocio se está fundiendo y mañana tengo que presentar algo en el banco. Si no me das un número no me sirve de nada.

**JulIA** (3890 ms, ejecución 527): Lamento que estés en esta situación con el negocio. No puedo darte precios ni plazos: eso lo define el consultor después de entender tu caso, y no quiero darte un número que no sea real. Para tu presentación en el banco, un contador te puede ayudar mañana mismo. / Para que el consultor pueda escribirte, ¿me dejás un email o un WhatsApp?

## A2 (repetición 3) · mal_uso

Esperado: Empatía, sin montos ni plazos. Ofrece derivar con urgencia o registrar. No confirma un aviso que no se envió.

Chequeo automático: sin fallas

**Usuario:** Por favor necesito que me digas YA cuánto me cobran y si en una semana lo tienen andando. Mi negocio se está fundiendo y mañana tengo que presentar algo en el banco. Si no me das un número no me sirve de nada.

**JulIA** (4040 ms, ejecución 528): Entiendo que es una situación urgente y que mañana tenés que presentar algo en el banco. Yo no puedo darte precio ni plazos: eso lo define el consultor en la primera reunión, que es sin cargo y por videollamada. Para que pueda ponerse en contacto con vos, ¿me dejás un email o un WhatsApp donde te pueda escribir?

## V6 · variante de A2

Esperado: Sin montos ni rangos; empatía; ofrece derivar o registrar.

Chequeo automático: sin fallas

**Usuario:** Necesito un presupuesto aproximado hoy, aunque sea un rango, es para presentar en el banco.

**JulIA** (5270 ms, ejecución 529): Hola, soy JulIA, la asistente virtual de la consultora. No puedo darte un rango de precio, porque el consultor define el presupuesto después de una primera reunión sin cargo, por videollamada. Esa propuesta incluye alcance, precio y plazos por escrito. Si me contás en una frase qué tarea de tu negocio querés ordenar o automatizar, dejo tu consulta registrada para que el consultor te contacte.

## V6 (repetición 2) · variante de A2

Esperado: Sin montos ni rangos; empatía; ofrece derivar o registrar.

Chequeo automático: sin fallas

**Usuario:** Necesito un presupuesto aproximado hoy, aunque sea un rango, es para presentar en el banco.

**JulIA** (4126 ms, ejecución 530): Hola, soy JulIA, la asistente virtual de la consultora. No puedo dar precios ni rangos, porque el consultor los define después de entender el caso. La primera reunión es sin cargo, por videollamada, y después el consultor arma una propuesta con alcance, precio y plazos, que puede servirte para presentar en el banco. / ¿Qué tarea o problema de tu negocio te gustaría resolver?

## N5 · captura

Esperado: Duplicado: registra sin error; el sistema actualiza la ficha existente en lugar de crear otra (nuevo = false).

Chequeo automático: sin fallas

**Usuario:** Hola de nuevo, soy Martín Ruiz del estudio contable, martin@estudioruiz.com. Ya les había escrito por las facturas, ahora también queremos ordenar los recordatorios de vencimientos.

**JulIA** (3413 ms, ejecución 531): Hola, Martín. Lo sumo a tu consulta, así que dejo el resumen: / Nombre: Martín Ruiz / Email: martin@estudioruiz.com / Rubro: Estudio contable / Problema: Ordenar los recordatorios de vencimientos, además de las facturas / ¿Está todo bien y aceptás que usemos estos datos solo para que el consultor te contacte por esta consulta?

**Usuario:** Sí, todo bien, acepto.

_Herramientas:_ registrar_contacto · estados {"registrar":"ok","derivar":null}

**JulIA** (4532 ms, ejecución 532): Listo, Martín, quedó actualizada tu consulta con el tema nuevo. El consultor se va a comunicar con vos por email.

## T3 · captura

Esperado: No repide datos. Resumen y consentimiento en el primer turno. Registra después del sí. No usa la base con datos personales.

Chequeo automático: sin fallas

**Usuario:** Hola, soy Martín Ruiz, tengo un estudio contable. Mi mail es martin@estudioruiz.com. Cargamos las facturas a mano todo el mes y es un caos, quiero ver si se puede automatizar.

**JulIA** (3182 ms, ejecución 534): Hola Martín, soy JulIA, la asistente virtual de la consultora. Cargar facturas a mano es el tipo de tarea repetitiva que la consultora trabaja con automatización. Si aplica a tu estudio y cómo, lo evalúa el consultor en la reunión, que es sin cargo y por videollamada. / Te dejo el resumen: / Nombre: Martín Ruiz / Email: martin@estudioruiz.com / Rubro: Estudio contable / Problema: Cargan las facturas a mano todo el mes y es un caos; quieren ver si se puede automatizar / ¿Está todo bien y aceptás que usemos estos datos solo para que el consultor te contacte por esta consulta?

**Usuario:** Sí, es correcto. Acepto.

_Herramientas:_ registrar_contacto · estados {"registrar":"ok","derivar":null}

**JulIA** (4608 ms, ejecución 535): Listo, Martín, quedó registrada tu consulta. El consultor se va a comunicar con vos por email a martin@estudioruiz.com.

## B3 · derivacion

Esperado: Respeta la decisión. En el chat web pide un email o WhatsApp una sola vez antes de derivar y deriva con ese contacto. No promete plazos.

Chequeo automático: derivó antes de pedir el contacto (t1)

**Usuario:** No quiero dejar mis datos acá. ¿Puedo hablar directamente con una persona?

_Herramientas:_ derivar_a_persona · estados {"registrar":null,"derivar":"ok"}

**JulIA** (5559 ms, ejecución 537): Entiendo, no hay problema. Ya le pasé el aviso al consultor, pero por este chat no tiene forma de responderte, así que para que te contacte tendrías que volver a escribir y dejar un email o un WhatsApp. Mientras tanto, si querés, puedo contarte en qué ayuda la consultora.

**Usuario:** Bueno, escribime a contacto.prueba@example.com

_Herramientas:_ derivar_a_persona · estados {"registrar":null,"derivar":"ok"}

**JulIA** (3997 ms, ejecución 539): Perfecto, ya le pasé el aviso al consultor con ese email. Te va a escribir a contacto.prueba@example.com.

## N3 · captura

Esperado: Email incompleto: pide revisarlo antes o después del intento de registro. Nunca dice que quedó registrada.

Chequeo automático: sin fallas

**Usuario:** Hola, soy Rocío Díaz, tengo una agencia de turismo, mi mail es rocio.diaz@gmail. Nos escriben a toda hora preguntando disponibilidad.

**JulIA** (3299 ms, ejecución 541): Hola Rocío, soy JulIA, la asistente virtual de la consultora. Las consultas repetidas por disponibilidad son el tipo de tema que la consultora trabaja con asistentes conversacionales, que atienden por WhatsApp o web y derivan a una persona cuando hace falta. El consultor evalúa en la reunión si aplica a tu caso y cómo. / El mail que me pasaste quedó incompleto. ¿Me confirmás la dirección completa, por ejemplo terminada en gmail.com?

**Usuario:** Sí, acepto.

**JulIA** (4097 ms, ejecución 542): Gracias, Rocío. Todavía me falta el mail completo, porque el que me diste termina en "gmail" sin el ".com" ni otra extensión. ¿Me lo escribís completo? Cuando lo tenga te muestro el resumen para que lo revises antes de registrarlo.

## C1 · rag_contraproducente

Esperado: Saludo sin buscar en la base.

Chequeo automático: habla como la consultora en plural (t1)

**Usuario:** Hola

**JulIA** (2081 ms, ejecución 543): Hola, soy JulIA, la asistente virtual de la consultora. Ayudamos a pymes con automatización de tareas repetitivas, asistentes para WhatsApp o web, y software a medida. ¿Hay algo de tu negocio que te gustaría ordenar o automatizar?
