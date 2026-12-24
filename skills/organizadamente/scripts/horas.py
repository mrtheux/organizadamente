"""Horas presumidas a partir das transcrições locais do Claude Code.

Soma o tempo exato entre eventos seguidos do mesmo dia. Pausas de 1 hora ou mais
não contam. O intervalo pertence a quem o encerra: a IA ou a pessoa.
Usa o fuso horário do computador.
"""
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

LIMITE = timedelta(hours=1)


def pasta_transcricoes(projeto):
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(projeto))


def _eventos(arquivo):
    with open(arquivo, encoding="utf-8", errors="ignore") as linhas:
        for linha in linhas:
            try:
                o = json.loads(linha)
                if o.get("type") not in ("user", "assistant") or o.get("isMeta"):
                    continue
                quando = datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).astimezone()
            except (ValueError, KeyError, AttributeError):
                continue
            conteudo = (o.get("message") or {}).get("content")
            retorno = isinstance(conteudo, list) and any(
                isinstance(p, dict) and p.get("type") == "tool_result" for p in conteudo)
            yield quando, "ia" if o["type"] == "assistant" or retorno else "usuario"


def calcular(pasta):
    evs = sorted(e for arq in Path(pasta).glob("*.jsonl") for e in _eventos(arq))
    dias = {}
    for (a, _), (b, dono) in zip(evs, evs[1:]):
        if a.date() == b.date() and b - a < LIMITE:
            dia = dias.setdefault(a.date().isoformat(), {"ia": 0.0, "usuario": 0.0})
            dia[dono] += (b - a).total_seconds() / 3600
    total = {q: round(sum(d[q] for d in dias.values()), 2) for q in ("ia", "usuario")}
    return {"total": total, "dias": {d: {q: round(v, 2) for q, v in x.items()} for d, x in dias.items()}}
