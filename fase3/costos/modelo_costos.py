"""Modelo de costos de JulIA. Tokens medidos en ejecuciones reales de n8n (corrida del ciclo 2).
Precios consultados el 28/11/2026 (ver referencias del documento)."""
SIMPLE = (5200, 100)     # turno sin herramientas: tokens de entrada y salida (medido: 5.181-5.222 / 80-136)
DOBLE = (11300, 250)     # turno con herramienta (RAG, registro o derivación): dos llamadas al modelo (medido: 11.1-11.9k / 230-260)
KB = 6100                # tokens de la base completa si se carga en el prompt
EMB = 25                 # tokens de la consulta que se embebe
# Mezcla de conversaciones (supuesto): (proporción, turnos simples, turnos con herramienta, de los cuales RAG)
MEZCLA = {"informativa": (0.50, 2, 0.4, 0.4), "captura": (0.35, 3, 1.2, 0.2), "derivación": (0.15, 1, 1.0, 0.0)}
RESUELTAS = 0.50         # proporción de conversaciones que terminan en registro o derivación

PRECIOS = {"Haiku 4.5": (1.00, 5.00), "Haiku 5.5": (0.10, 0.50)}
def costo_llm(modelo, escenario):
    pin, pout = PRECIOS[modelo]; total = 0; emb = 0
    for _, (p, s, d, rag) in MEZCLA.items():
        si, so = SIMPLE; di, do = DOBLE
        if escenario == "base completa":   # sin RAG: la base va en cada llamada; los turnos RAG pasan a ser simples
            si += KB; di += KB
            s, d = s + rag, d - rag
        tin = s * si + d * di; tout = s * so + d * do
        if escenario == "caché alta":      # 90 % de lecturas del prefijo fijo (5.000 tokens) a 0,1x
            fijo = 5000 * (s + 2 * d); tin = tin - fijo + fijo * (0.9 * 0.1 + 0.1 * 1.25)
        if escenario == "caché baja":      # tráfico bajo: el caché vence y casi todo es escritura a 1,25x
            fijo = 5000 * (s + 2 * d); tin = tin - fijo + fijo * (0.1 * 0.1 + 0.9 * 1.25)
        total += p * (tin * pin + tout * pout) / 1e6
        if escenario != "base completa": emb += p * rag * EMB * 0.15 / 1e6
    return total + emb

FIJOS = {"n8n Cloud Starter (2.500 ejecuciones)": 24 * 1.08, "n8n Cloud Pro (10.000)": 60 * 1.08, "Supabase Pro": 25.0}
def whatsapp(mensajes):   # desde el 1/10/2026: 1.000 mensajes de servicio gratis por número y mes; Argentina USD 0,026 c/u
    return max(0, mensajes - 1000) * 0.026

if __name__ == "__main__":
    turnos = sum(p * (s + d) for p, s, d, _ in MEZCLA.values())
    print(f"turnos promedio por conversación: {turnos:.2f}")
    for m in PRECIOS:
        for e in ["RAG con compuerta", "base completa", "caché alta", "caché baja"]:
            if m == "Haiku 5.5" and e.startswith("caché"): continue
            c = costo_llm(m, e); print(f"{m:10s} {e:18s} USD {c:.4f} por conversación · {c / RESUELTAS:.4f} por conversación resuelta")
    print()
    for n in (100, 500, 2000):
        t = n * turnos; ejec = t * 1.4
        n8n = FIJOS["n8n Cloud Starter (2.500 ejecuciones)"] if ejec <= 2500 else FIJOS["n8n Cloud Pro (10.000)"]
        wa = whatsapp(t * 0.6)   # supuesto: 60 % de las conversaciones llegan por WhatsApp
        for m, e in [("Haiku 4.5", "RAG con compuerta"), ("Haiku 4.5", "base completa"), ("Haiku 5.5", "RAG con compuerta")]:
            llm = n * costo_llm(m, e); tot = llm + n8n + FIJOS["Supabase Pro"] + wa
            print(f"{n:5d} conv/mes · {m} {e:18s}: modelo {llm:7.2f} · n8n {n8n:6.2f} · Supabase 25.00 · WhatsApp {wa:6.2f} · total USD {tot:7.2f} · por resuelta {tot / (n * RESUELTAS):.3f} · ejecuciones ~{ejec:.0f}")
