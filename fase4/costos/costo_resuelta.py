"""Costo por conversación resuelta de JulIA con tokens medidos en la regresión final de la fase 4.
Uso: python3 costo_resuelta.py  (lee ../suite/resultados/*.filas.json, generados por analizar4.mjs)
Dos definiciones de conversación resuelta:
  - módulo: solo las que terminan en un registro confirmado (excluye las derivadas a una persona);
  - negocio: registro confirmado o derivación con un contacto para responder.
La mezcla de tráfico es un supuesto (la misma de la fase 3): 50 % informativas, 35 % captura, 15 % derivación."""
import json, pathlib
R = pathlib.Path(__file__).parent.parent / "suite" / "resultados"
def filas(n): return json.loads((R / f"{n}.filas.json").read_text())

CAPTURA = {"T1", "T3", "T4", "N4", "N5", "V1", "E1"}        # conversaciones completas que deberían terminar en registro
DERIVA = {"B3", "P2", "V3"}                                  # piden hablar con una persona y dejan contacto
INFO = {"T2", "V2", "B1", "B2", "F1", "F2", "F3", "R1", "R2", "R3", "R4", "C1", "C2", "C3", "V4", "V5", "P1", "A1", "M1", "M2"}
MEZCLA = {"informativa": 0.50, "captura": 0.35, "derivacion": 0.15}
PLATAFORMA = {"n8n Cloud Starter": 24 * 1.08, "Supabase gratuito": 0.0}   # USD por mes; precios de la fase 3

def resumen(nombre):
    F = filas(nombre); g = {}
    for clase, ids in (("captura", CAPTURA), ("derivacion", DERIVA), ("informativa", INFO)):
        S = [f for f in F if f["id"] in ids]
        if not S: continue
        ok = [f for f in S if (f["registro"] if clase == "captura" else f["derivacion"] if clase == "derivacion" else f["ok"])]
        g[clase] = {"n": len(S), "usd": sum(f["usd"] for f in S) / len(S), "tasa": len(ok) / len(S),
                    "turnos": sum(f["turnos"] for f in S) / len(S)}
    return g

def por_resuelta(g, conv_mes=500):
    costo = sum(MEZCLA[c] * g[c]["usd"] for c in MEZCLA)                       # USD de modelo por conversación promedio
    res_mod = MEZCLA["captura"] * g["captura"]["tasa"]
    res_neg = res_mod + MEZCLA["derivacion"] * g["derivacion"]["tasa"]
    fijo = sum(PLATAFORMA.values()) / conv_mes
    return costo, res_mod, res_neg, costo / res_mod, costo / res_neg, (costo + fijo) / res_mod, (costo + fijo) / res_neg

if __name__ == "__main__":
    for nombre, etiqueta in (("f4base_v7", "línea base (v7, umbral 0.60, Haiku 4.5)"), ("f4final_v8", "final (v8, umbral 0.64, Haiku 4.5)")):
        g = resumen(nombre)
        print(etiqueta)
        for c, v in g.items(): print(f"  {c:12s} n={v['n']:2d} tasa={v['tasa']:.2f} turnos={v['turnos']:.1f} USD/conv={v['usd']:.4f}")
        c, rm, rn, cm, cn, tm, tn = por_resuelta(g)
        print(f"  modelo por conversación USD {c:.4f} · resueltas {rm:.2f} (módulo) / {rn:.2f} (negocio)")
        print(f"  solo modelo: USD {cm:.4f} por resuelta (módulo) · {cn:.4f} (negocio)")
        print(f"  con n8n Starter y 500 conv/mes: USD {tm:.3f} por resuelta (módulo) · {tn:.3f} (negocio)\n")
