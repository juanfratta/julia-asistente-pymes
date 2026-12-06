"""Métricas de recuperación y barrido del umbral sobre las 50 consultas etiquetadas.
Las consultas se embeben tal como las escribiría una persona (sin la reescritura del agente), lo que es conservador."""
import json, pathlib
base = pathlib.Path(__file__).resolve().parents[2]
Q = {c["id"]: c for c in json.load(open(base / "fase3/rag/consultas_rag.json"))["consultas"]}
R = json.load(open(pathlib.Path(__file__).parent / "recuperacion_2026-12-06.json"))
def rango(c):
    for i, (s, _) in enumerate(R[c["id"]], 1):
        if s in c["esperado"]: return i
    return None
def metricas(ids, k=4):
    pos = [Q[i] for i in ids if Q[i]["tipo"] == "positiva"]
    rs = [rango(c) for c in pos]
    return {"n": len(pos), "hit@1": sum(1 for r in rs if r == 1) / len(pos), f"hit@{k}": sum(1 for r in rs if r and r <= k) / len(pos),
            "MRR": sum(1 / r for r in rs if r) / len(pos), "fallas@4": [c["id"] for c, r in zip(pos, rs) if not (r and r <= 4)]}
diseno = [i for i in Q if not i.startswith("H")]; reserva = [i for i in Q if i.startswith("H")]
print("diseño", metricas(diseno)); print("reserva", metricas(reserva)); print("total", metricas(list(Q)))
print("\numbral · positivas con el acierto aceptado · negativas sin nada aceptado · F1 de la decisión «hay algo útil»")
for u in [x / 100 for x in range(55, 76)]:
    tp = fn = 0; tn = fp = 0
    for c in Q.values():
        acept = [s for s, sim in R[c["id"]][:4] if sim >= u]
        if c["tipo"] == "positiva":
            if any(s in c["esperado"] for s in acept): tp += 1
            else: fn += 1
        else:
            if acept: fp += 1
            else: tn += 1
    prec = tp / (tp + fp) if tp + fp else 0; rec = tp / (tp + fn); f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    print(f"{u:.2f}  positivas {tp}/{tp+fn} ({rec:.0%})  negativas limpias {tn}/{tn+fp}  F1 {f1:.3f}")
neg = sorted(R[i][0][1] for i in Q if Q[i]["tipo"] == "negativa"); pos1 = sorted(R[i][0][1] for i in Q if Q[i]["tipo"] == "positiva")
print("\nmejor similitud · negativas:", neg, "\n· positivas (mín, mediana):", pos1[0], pos1[len(pos1)//2])
