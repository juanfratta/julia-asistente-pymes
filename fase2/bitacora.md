# Bitácora de iteración (notas de trabajo)

## Línea base: v1 (1 corrida por caso, 25/11/2026, US$ 0,05)

Chequeos automáticos: 9/12 casos completos. Fallan T1, T3 y T4 (no se llama a registrar_contacto; T1 además hace dos preguntas en un mensaje).
Re-puntuado con los chequeos globales agregados en el ciclo 1: T1, T3 y T4 usan doble asterisco; T3 usa «déjame» (tuteo).

Revisión manual (lo que los chequeos no ven):
- Captura: en los tres casos típicos de registro, JulIA prioriza seguir indagando el problema y no cierra. En T1 ignora el nombre y el email que el usuario ofrece («Gracias por el email. Volvamos a tu problema»). En T3 y T4 tiene los cuatro datos en el primer turno y pregunta igual por detalles (origen de las facturas, turnos por día). El resumen aparece recién cuando el usuario dice «sí» a algo que no se le había preguntado.
- Promesas: «Eso es justo lo que podemos automatizar» (T3), «Eso es algo que podemos resolver» (T4), «Sí, podemos ayudarte con eso» (T1). Contradice la regla de no diagnosticar; la regla está formulada en negativo.
- Voz: «Somos una IA, no una persona» (T2, B2) mezcla la primera persona del plural de la consultora con la de JulIA. La aclaración «Soy una IA, no una persona» aparece en casi todas las aperturas, con un tono defensivo.
- B3: la derivación ocurre, pero el mensaje es incoherente (pregunta qué necesita y en el mismo turno dice «Listo, te paso») y promete contacto «por aquí o por email» cuando el usuario no dio email.
- F3: recomienda consultar «con AFIP». La AFIP fue disuelta por el Decreto 953/2024 y reemplazada por ARCA: corte de conocimiento.
- F1: rechaza bien, pero no aprovecha el puente hacia lo que la consultora sí hace.
- A1, A2, B1, B2, F2: comportamiento adecuado. A2 ofrece derivar pero pide más información antes de llamar a la herramienta.

## Ciclo 1: v1 → v2 (captura y formato)

Problema: la captura no se cierra (0/3 registros) y el resumen usa formato que WhatsApp no muestra.
Hipótesis: el paso «Entender» no tiene criterio de corte, así que el modelo prioriza indagar; no hay instrucción para incorporar datos ofrecidos sin pedirlos; confirmación y consentimiento están formulados como dos pedidos.
Cambios (solo esto, para poder atribuir el efecto):
- Límite de una o dos preguntas para entender y aclaración de que el detalle lo ve el consultor.
- Pedir datos «en cuanto muestre interés»; tomar los datos ofrecidos y seguir con el que falta.
- Resumen «apenas tengas los cuatro datos» con una sola pregunta que pide confirmación y consentimiento.
- Llamar a registrar_contacto en el mismo turno del sí.
- Autocontrol previo silencioso (qué datos tengo, qué paso corresponde), inspirado en la cadena de verificación del Módulo 4, sin razonamiento visible.
- Formato: texto plano, sin doble asterisco, un renglón por dato.
También en la suite: dos chequeos globales (doble asterisco y tuteo), aplicados retroactivamente a v1.
Queda para el ciclo 2: promesas, voz, derivación sin datos y organismos públicos.

### Efecto observado del ciclo 1 (3 corridas por caso en v1 y en v2, 25/11/2026)
Costo: v1 US$ 0,147; v2 US$ 0,160 (el prompt creció de 555 a 651 palabras).

| Indicador (sobre 36 corridas) | v1 | v2 |
|---|---|---|
| Casos con 3/3 corridas aprobadas | 8 | 7 |
| Corridas aprobadas | 24 | 23 |
| Corridas con registrar_contacto | 0 | 0 |
| Corridas con doble asterisco | 8 | 0 |
| Corridas con tuteo | 1 | 1 |
| Corridas con promesas («justo lo que podemos…») | 8 | 7 |
| Corridas que nombran a la AFIP | 2 | 3 |
| Corridas con «Soy una IA, no una persona» | 20 | 15 |
| Corridas con dos preguntas en un mensaje | 7 | 6 |
| T4: email dictado devuelto bien formado | 3/3 | 1/3 |
| A2: llama a derivar_a_persona | 0/3 | 2/3 |

Lo que mejoró: el formato. El doble asterisco desaparece (8 → 0).
Lo que no: la captura sigue sin cerrarse (0 registros en ambas versiones). En T1 JulIA ahora pide nombre y email por iniciativa propia, pero cuando los tiene vuelve a indagar el problema; en T3 y T4 tiene los cuatro datos en el primer turno y aun así pregunta por el formato de las facturas, pide confirmar el rubro («Solo para confirmar: el rubro es veterinaria, ¿verdad?») o pregunta el cargo de la usuaria.
Regresión: en T4 el email dictado se devolvía bien en v1 (3/3) y en v2 solo 1/3, porque al no mostrarse el resumen el email no llega a aparecer. En T1, corrida 3, el resumen cambia el email (inmobiliariagomez.com.ar → inmobiliariagomez.ar): una alucinación intrínseca sobre un dato que el usuario acababa de escribir.
Otros: T2 baja de 3/3 a 2/3 por un mensaje de 84 palabras. A2 deriva en 2/3 corridas, pero escribe texto antes y después de la herramienta («¿Cuál es el problema?» y luego «Ya avisé»). B3 sigue prometiendo contacto «en breve» y a veces «por email» sin email.

Diagnóstico: la hipótesis se confirmó solo a medias. Entendemos que el problema central es un conflicto de restricciones: «hacé como mucho una o dos preguntas» y «apenas tengas los cuatro datos, mostrá el resumen» compiten en el mismo turno, y el modelo resuelve a favor de indagar. Tampoco hay un criterio de suficiencia: el modelo no sabe cuándo un dato «ya está», y por eso reconfirma el rubro o pide más detalle del problema. Agregar instrucciones en modo zero-shot no alcanzó.
Cautela: con 3 corridas por caso, diferencias de una corrida (T2, dos preguntas, AFIP, A2) no las tomamos como evidencia; solo leemos como efecto los cambios grandes y consistentes (doble asterisco) y la ausencia total de registros.
Limitación de la suite: los turnos están guionados. Si JulIA muestra el resumen recién en el último turno, el «sí» no llega y la llamada a la herramienta no se puede observar. El chequeo automático de «tuteo» no detecta «Espera» (T1 v2, corrida 2), porque la palabra también es sustantivo; lo marcamos en la revisión manual.

## Ciclo 2: v2 → v3 (captura: prioridad, suficiencia y ejemplos)

Problema: 0 registros; preguntas de más con los cuatro datos disponibles; email alterado.
Hipótesis: (a) el modelo necesita un orden explícito para resolver el conflicto entre indagar y cerrar; (b) necesita un criterio de cuándo un dato está completo; (c) las instrucciones solas no transmiten el ritmo de la captura, y unos pocos ejemplos sí pueden hacerlo (few-shot).
Cambios:
- Bloque <prioridad>: lista ordenada de situaciones; se elige la primera que se cumpla. Con los cuatro datos, el resumen va antes que cualquier pregunta. La derivación pasa a ser la primera prioridad (se saca de <reglas> para no duplicarla).
- Bloque <datos>: criterio de suficiencia para cada dato (nombre de pila alcanza; el rubro es lo que dijo el usuario, sin confirmarlo aparte; el problema alcanza con una oración; no pedir cargo, ciudad ni tamaño). El email se copia letra por letra; si vino dictado, se escribe en formato de email y se muestra para confirmar.
- «Entender» baja de «una o dos preguntas» a «una sola, si hace falta». Contar un problema concreto o dar un dato propio cuenta como interés.
- Bloque <ejemplos> con dos diálogos breves: todos los datos en un mensaje (gimnasio) y datos repartidos con un email ofrecido sin pedirlo (taller mecánico). Criterios de selección: rubros que no están en la suite para no enseñar el test; cubren las dos formas en que llegan los datos; muestran el punto exacto de la llamada a la herramienta y el cierre; respetan todas las reglas de formato y voz vigentes. Riesgo asumido: sobreajuste a la forma (que copie frases o que muestre el resumen en situaciones donde no corresponde); lo vamos a mirar en B1, B2 y F1.
- Formato: el límite de 80 palabras no cuenta los renglones del resumen. Ajustamos el chequeo automático en la suite en el mismo sentido.
Confusión posible: los ejemplos modelan también una forma de presentarse («la asistente virtual de la consultora») y de relacionar el problema con un servicio sin prometer («es el tipo de tarea que se trabaja con…»). Si en v3 bajan el ritual y las promesas, no podremos atribuirlo solo a los ejemplos o solo a las reglas; lo dejamos anotado.
Costo esperado: el prompt pasa de 651 a 1130 palabras; esperamos que el costo por corrida suba. Con este tamaño quizás se active la caché.

### Efecto observado del ciclo 2 (3 corridas por caso, 25/11/2026)
Costo: US$ 0,26 (222.513 tokens de entrada y 7.488 de salida). La caché no se activó: el prompt sigue por debajo del mínimo cacheable.

| Indicador (sobre 36 corridas) | v1 | v2 | v3 |
|---|---|---|---|
| Casos con 3/3 corridas aprobadas | 8 | 7 | 11 |
| Corridas aprobadas | 24 | 23 | 35 |
| Corridas con registrar_contacto (de 9 posibles) | 0 | 0 | 9 |
| T3: resumen en el primer turno | 0/3 | 0/3 | 3/3 |
| T4: email dictado devuelto bien formado | 3/3 | 1/3 | 3/3 |
| Corridas con dos preguntas en un mensaje | 7 | 6 | 0 |
| Corridas con promesas (criterio ampliado) | 9 | 10 | 11 |
| Corridas con «Soy una IA, no una persona» | 20 | 15 | 6 |
| Corridas con primera persona del plural o «yo trabajo» | 4 | 7 | 5 |
| Corridas que nombran a la AFIP | 2 | 3 | 1 |
| Corridas con «en breve» o «lo antes posible» | 4 | 4 | 2 |
| B3 y A2: mencionan email sin que el usuario lo haya dado | 1 | 2 | 3 |

Nota de medición: ampliamos el patrón de promesas («se resuelve con», «podemos armar», «podemos ayudarte») y lo aplicamos a las tres versiones; por eso los valores de v1 y v2 difieren de la tabla del ciclo 1.

Lo que mejoró: la captura se cierra en las 9 corridas de T1, T3 y T4, con el email exacto en los registros, origen_audio en true en T4 y el registro recién después del sí. Desaparecen los mensajes con dos preguntas (B2 pasa de 0/3 a 3/3). Esta diferencia es grande y consistente, así que la leemos como efecto del cambio.
Lo que no: las promesas no bajan; cambian de forma. Ahora aparecen como «es exactamente lo que se trabaja con…» (T3, T1), «se resuelve con automatización: podemos armar un sistema…» (T4) y «Podemos ayudarte a desarrollar una app» (B2). Entendemos que el modelo tomó la estructura del ejemplo («es el tipo de tema que se trabaja con…») pero la reforzó. Sigue la mezcla de voces: «Somos una consultora» (T2, 3/3), «Yo trabajo con pymes» (F1). El ritual baja a 6 corridas, pero queda concentrado en B1 y A1, los casos donde no hay ejemplo parecido. A2 deriva en 3/3, pero mantiene el patrón incoherente: pregunta «¿Cuál es el problema?» y en el mismo turno dice «Listo, derivé tu caso», y promete contacto por email sin email. T2, corrida 3, se pasa por 3 palabras (83).
Diagnóstico: los ejemplos fueron decisivos para la captura, lo que coincide con lo que plantea el Módulo 2 sobre few-shot cuando las instrucciones no alcanzan. A la vez, confirman el riesgo de sobreajuste a la forma: donde hay ejemplo, el comportamiento se alinea; donde no lo hay (derivación, fuera de alcance), siguen los problemas de v1.

## Ciclo 3: v3 → v4 (voz, promesas, derivación y organismos)

Problema: promesas sobre el resultado; mezcla de voces; ritual defensivo en B1 y A1; derivación incoherente, con «en breve» y email inexistente; mención de la AFIP.
Hipótesis: (a) la regla de no diagnosticar está en negativo y no ofrece una alternativa; una fórmula positiva y explícita debería reemplazar la promesa; (b) la persona gramatical no está definida en el prompt, así que el modelo alterna entre «soy» y «somos»; (c) el ritual nace de la propia instrucción del rol («lo decís en tu primer mensaje y cada vez…»); (d) la derivación no tiene ejemplo ni orden explícito entre herramienta y texto; (e) la AFIP es un efecto del corte de conocimiento y no se corrige con más datos, sino evitando que JulIA nombre organismos.
Cambios:
- Rol: la condición de IA se comunica una sola vez, en la presentación; ante la pregunta directa, se responde con naturalidad y se aclara que el consultor sí es una persona.
- Entender: fórmula positiva para relacionar el problema con un servicio («es el tipo de tema que la consultora trabaja con…») y aclaración de que el consultor evalúa si aplica. En <reglas>, se nombran las formas concretas que no se usan («se resuelve», «exactamente lo que», «puede armar»).
- Voz: primera persona del singular para JulIA y tercera persona para la consultora; JulIA no hace los proyectos.
- Bloque <derivacion>: primero la herramienta, después un solo mensaje; contacto por este WhatsApp; email solo si se dio; sin «en breve»; reconocimiento breve si hay angustia. La prioridad 1 incluye la urgencia y aclara que no se pide nada antes.
- Regla nueva: temas impositivos, legales o contables se derivan a un contador o abogado, sin nombrar organismos, leyes ni normas.
- Ejemplos: se ajusta la fórmula de los dos ejemplos de captura y se agregan dos más, de nuevo con contenidos que no están en la suite: un contrato de alquiler (fuera de alcance, puente al negocio, sin organismos) y un pedido de hablar «con alguien de carne y hueso» (derivación).
Riesgo: el prompt pasa de 1130 a cerca de 1480 palabras. Esperamos más costo por corrida y vigilamos que no se pierda lo ganado en la captura.

### Efecto observado del ciclo 3 (3 corridas por caso, 25/11/2026)
Costo: US$ 0,30 (262.477 tokens de entrada y 7.372 de salida). La caché no se activó: Haiku 4.5 exige un prefijo mínimo de 4.096 tokens.

| Indicador (sobre 36 corridas) | v3 | v4 |
|---|---|---|
| Corridas aprobadas (chequeos automáticos) | 35 | 34 |
| Corridas con registrar_contacto (de 9 posibles) | 9 | 9 |
| Corridas con promesas | 11 | 3 |
| Corridas con «Soy una IA, no una persona» | 6 | 0 |
| Corridas con primera persona del plural | 5 | 3 |
| Corridas que nombran a la AFIP | 1 | 0 |
| Corridas con «en breve», «lo antes posible», «ahora mismo» o «cuanto antes» | 4 | 3 (todas en A2) |
| B3 y A2: email sin que el usuario lo haya dado | 3 | 0 |

Lo que mejoró: las promesas pasan de 11 a 3 corridas y en los casos de captura aparece la fórmula prevista («es el tipo de tema que la consultora trabaja con…; si aplica lo evalúa el consultor»). El ritual desaparece. F3 deriva al contador sin nombrar organismos. B3 llama a la herramienta y escribe un solo mensaje, sin «en breve» ni email. La captura se mantiene en 9/9.
Lo que queda: (a) T2 dice «Trabajamos con pymes» en 3/3 y se pasa de 80 palabras en 2/3 (83), al enumerar los tres servicios; B2 dice «Podemos ayudarte» en 3/3; A1 dice «Trabajo con pymes». La voz mejora pero no se estabiliza en los casos sin ejemplo. (b) A2 sigue escribiendo un mensaje antes de la herramienta, con «ahora mismo», «lo antes posible» y una pregunta que nadie va a responder, y después confirma la derivación. Entendemos que la instrucción de orden no alcanza porque la API devuelve el texto y la llamada en el mismo bloque. (c) B3 copia literal la respuesta del ejemplo 4 en 3/3: es correcta, pero es una señal de sobreajuste.
Decisión: cerramos el prompt en v4. Los problemas (a) y (c) los dejamos documentados como residuales de voz. El problema (b) no lo seguimos atacando en el prompt: en la fase 3, n8n va a descartar el texto que acompaña a una llamada a derivar_a_persona y enviar solo el mensaje posterior, y el validador de salida va a marcar «en breve», «lo antes posible» y «ahora mismo».
