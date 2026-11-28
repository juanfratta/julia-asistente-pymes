# Suite de pruebas de JulIA · Fase 2

Esta carpeta corre los 12 casos de prueba contra Claude Haiku 4.5 y guarda los resultados observados.

## Qué hay

- `prompts/v1.md` a `prompts/v4.md`: las cuatro versiones del system prompt; la v4 es la final de la Fase 2.
- `herramientas.json`: definición de `registrar_contacto` y `derivar_a_persona` (el contrato que ve el modelo).
- `casos.json`: los 12 casos (4 típicos, 3 de borde, 3 fuera de alcance, 2 adversariales), con la entrada, el comportamiento esperado y los chequeos automáticos.
- `correr_suite.mjs`: el script. Simula lo que haría n8n con las herramientas (devuelve ok o error) y aplica los chequeos.

## Cómo correrlo

Requiere Node 18 o superior. No hay que instalar nada.

1. Primero conviene probar un solo caso, una sola vez, para verificar la clave:

   ```
   ANTHROPIC_API_KEY=tu_clave node correr_suite.mjs v1 1 --caso=T2
   ```

   En Windows (PowerShell): `$env:ANTHROPIC_API_KEY="tu_clave"; node correr_suite.mjs v1 1 --caso=T2`

2. Si anda, se corre la suite completa (3 repeticiones por caso):

   ```
   ANTHROPIC_API_KEY=tu_clave node correr_suite.mjs v1
   ```

3. Los resultados quedan en `resultados/v1.json`; el `.md` tiene el mismo contenido en formato de lectura.

## Costo

Cada corrida completa hace alrededor de 120 llamadas cortas a Haiku 4.5. El script informa el costo estimado al terminar; debería rondar un dólar o menos.

## Nota

Los chequeos automáticos son indicativos (por ejemplo, cuentan palabras o buscan montos). La valoración de cada caso se hace leyendo las respuestas contra el comportamiento esperado.
