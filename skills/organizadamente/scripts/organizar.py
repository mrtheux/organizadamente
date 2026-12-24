#!/usr/bin/env python3
"""OrganizadaMente: uma etapa por vez, testada antes de avançar.

  organizar.py preparar              cria .entrega/ no projeto atual
  organizar.py status                mostra etapas, etapa atual e próximo passo
  organizar.py iniciar E02           inicia uma etapa (só se nada estiver aberto)
  organizar.py passo "texto"         registra o próximo passo da etapa atual
  organizar.py testar E02            marca a etapa como pronta para teste
  organizar.py concluir E02          conclui após o ok da pessoa
  organizar.py ideia "texto"         guarda uma ideia sem mudar de etapa
  organizar.py pendencia "texto"     guarda uma pendência
  organizar.py mapa                  gera .entrega/mapa.html
  organizar.py horas                 mostra as horas presumidas

hook-inicio e hook-fim são chamados pelo Claude Code.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horas  # noqa: E402

MODELOS = Path(__file__).resolve().parent.parent / "templates"
AUTORIZADOS = Path.home() / ".organizadamente" / "autorizados.json"
ATIVOS = ("em_andamento", "em_teste", "aguardando_validacao")
STATUS = ("pendente",) + ATIVOS + ("concluida",)


def raiz():
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()
    aqui = Path.cwd().resolve()
    return next((p for p in (aqui, *aqui.parents) if (p / ".entrega" / "etapas.json").exists()), aqui)


RAIZ = raiz()
ENT = RAIZ / ".entrega"
DADOS = ENT / "etapas.json"


def carregar():
    if not DADOS.exists():
        raise SystemExit("Este projeto ainda não tem .entrega/. Rode: organizar.py preparar")
    return json.loads(DADOS.read_text(encoding="utf-8-sig"))


def salvar(d):
    tmp = DADOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, DADOS)


def agora():
    return datetime.now().isoformat(timespec="minutes")


def texto(x):
    return x if isinstance(x, str) else x.get("texto") or x.get("nome", "")


def achar(d, eid):
    e = next((x for x in d["etapas"] if x["id"] == eid), None)
    if e is None:
        raise SystemExit(f"A etapa {eid} não existe.")
    return e


def atual(d):
    return next((e for e in d["etapas"] if e["status"] in ATIVOS), None)


def prontas(d):
    feitas = {e["id"] for e in d["etapas"] if e["status"] == "concluida"}
    return [e for e in d["etapas"] if e["status"] == "pendente" and set(e.get("depende_de", [])) <= feitas]


def problemas(d):
    ids = {e["id"]: e for e in d["etapas"]}
    erros = []
    if len(ids) != len(d["etapas"]):
        erros.append("Há etapas com o mesmo id.")
    abertas = [e["id"] for e in d["etapas"] if e["status"] in ATIVOS]
    if len(abertas) > 1:
        erros.append(f"Mais de uma etapa aberta ({', '.join(abertas)}). Só uma por vez.")
    for e in d["etapas"]:
        if e["status"] not in STATUS:
            erros.append(f"{e['id']} tem status inválido: {e['status']}.")
        for dep in e.get("depende_de", []):
            if dep not in ids:
                erros.append(f"{e['id']} depende de {dep}, que não existe.")
            elif e["status"] in ATIVOS and ids[dep]["status"] != "concluida":
                erros.append(f"{e['id']} foi iniciada antes de concluir {dep}.")
    restantes = dict(ids)
    while True:
        livres = [i for i, e in restantes.items() if not set(e.get("depende_de", [])) & set(restantes)]
        if not livres:
            break
        for i in livres:
            del restantes[i]
    if restantes:
        erros.append(f"Dependência circular entre: {', '.join(restantes)}.")
    return erros


# O hook executa o comando de teste sozinho. Para que um repositório clonado não
# execute nada por conta própria, só roda o que foi autorizado neste computador.
def assinatura(e):
    return hashlib.sha256(f"{RAIZ}\0{e['id']}\0{e['teste']}".encode()).hexdigest()


def autorizados():
    try:
        return set(json.loads(AUTORIZADOS.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return set()


def autorizar(e):
    AUTORIZADOS.parent.mkdir(parents=True, exist_ok=True)
    AUTORIZADOS.write_text(json.dumps(sorted(autorizados() | {assinatura(e)})), encoding="utf-8")


def gerar_handoff(d, e):
    lista = lambda xs, vazio: [f"- {texto(x)}" for x in xs or []] or [f"- {vazio}"]
    feitas = sum(x["status"] == "concluida" for x in d["etapas"])
    blocos = [
        ("1. Objetivo", [d.get("objetivo") or "Não informado."]),
        ("2. Onde estamos", [f"- {feitas} de {len(d['etapas'])} etapas concluídas.",
                             f"- Última: {e['id']} · {e['nome']} ({e.get('criterio', '')})"]),
        ("3. Arquivos trabalhados", lista(e.get("arquivos"), "Nenhum registrado.")),
        ("4. O que mudou", lista(e.get("o_que_mudou"), "Nada registrado.")),
        ("5. O que foi tentado e falhou", lista(e.get("tentativas"), "Nada registrado.")),
        ("6. O que vem a seguir", lista([f"{x['id']} · {x['nome']}: {x.get('criterio', '')}" for x in prontas(d)],
                                        "Todas as etapas foram concluídas.")),
        ("Pendências", lista(d.get("pendencias"), "Nenhuma.")),
        ("Ideias guardadas", lista(d.get("ideias"), "Nenhuma.")),
    ]
    md = f"# Handoff: {d.get('projeto') or RAIZ.name}\n\nAtualizado em {agora()}\n"
    md += "".join(f"\n## {t}\n\n" + "\n".join(ls) + "\n" for t, ls in blocos)
    (ENT / "handoff.md").write_text(md, encoding="utf-8")


def gerar_mapa(d):
    tk = ENT / "tokens.json"
    dados = {**d, "projeto": d.get("projeto") or RAIZ.name, "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
             "tokens": json.loads(tk.read_text(encoding="utf-8-sig")) if tk.exists() else {},
             "horas": horas.calcular(horas.pasta_transcricoes(RAIZ))}
    carga = json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c")
    modelo = (MODELOS / "mapa.html").read_text(encoding="utf-8")
    (ENT / "mapa.html").write_text(modelo.replace("/*DADOS*/null", carga), encoding="utf-8")


def finalizar(d, e):
    e.update(status="concluida", concluida_em=agora())
    e.pop("proximo_passo", None)
    salvar(d)
    gerar_handoff(d, e)
    gerar_mapa(d)
    return status(d, e)


def quando(e):
    """Data de conclusão no horário local, mesmo que tenha sido gravada em UTC."""
    try:
        return datetime.fromisoformat((e.get("concluida_em") or "").replace("Z", "+00:00")).astimezone()
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def bloco(titulo, itens):
    return [titulo] + [f"  - {i}" for i in itens] if itens else []


def status(d, recente=None):
    """Feito, estado atual e o que pede decisão: o mesmo formato que a skill usa nas respostas."""
    n = len(d["etapas"])
    concluidas = [e for e in d["etapas"] if e["status"] == "concluida"]
    ultima = recente or max(reversed(concluidas), key=quando, default=None)
    linhas = [f"{d.get('projeto') or RAIZ.name}  {'■' * len(concluidas)}{'□' * (n - len(concluidas))}  {len(concluidas)}/{n}"]
    if ultima:
        linhas += bloco("Feito", [f"{ultima['id']} · {ultima['nome']}"])
    e, decidir = atual(d), []
    if e:
        rotulo = {"em_andamento": "Em progresso", "em_teste": "Em teste", "aguardando_validacao": "Pronta para conferir"}
        linhas += bloco(rotulo[e["status"]], [f"{e['id']} · {e['nome']}"] +
                        ([f"Próximo passo: {e['proximo_passo']}"] if e.get("proximo_passo") else []))
        if e["status"] == "aguardando_validacao":
            decidir.append(f"{e['id']}: confira e responda ok. Pronta quando: {e.get('criterio', '')}")
    elif prontas(d):
        linhas += bloco("A seguir", [f"{prontas(d)[0]['id']} · {prontas(d)[0]['nome']}"])
        if d.get("ideias"):
            decidir.append(f"Ideias guardadas ({len(d['ideias'])}): alguma vira etapa?")
        decidir.append(f"Iniciar {prontas(d)[0]['id']} agora ou fazer uma pausa?")
    linhas += bloco("Para decidir", decidir)
    return "\n".join(linhas)


def hook_inicio():
    if not DADOS.exists():
        return
    print("Este projeto usa a skill organizadamente. Carregue-a antes de trabalhar no projeto.\n" + status(carregar()) +
          "\nRegras: uma etapa por vez; ideia nova vai para a lista de ideias; só avance com a etapa concluída."
          "\nResponda em blocos curtos, sem introdução: Feito, Em progresso (ou Pendente, A seguir) e Para decidir, com sua sugestão.")


def hook_fim():
    try:
        repetido = json.load(sys.stdin).get("stop_hook_active", False)
    except ValueError:
        repetido = False
    if not DADOS.exists():
        return 0

    def avisar(msg):
        print(json.dumps({"systemMessage": msg}, ensure_ascii=False))
        return 0

    def barrar(msg):
        # Devolve ao Claude uma vez. Se persistir, avisa a pessoa em vez de girar em falso.
        if repetido:
            return avisar(msg)
        print(msg, file=sys.stderr)
        return 2

    try:
        d = carregar()
        erros = problemas(d)
    except (ValueError, KeyError, TypeError) as exc:
        return barrar(f".entrega/etapas.json está inválido: {exc!r}")
    if erros:
        return barrar("\n".join(erros))
    e = next((x for x in d["etapas"] if x["status"] == "em_teste"), None)
    if e is None:
        return 0
    if not e.get("arquivos") or not e.get("o_que_mudou"):
        return barrar(f"Antes de testar {e['id']}, preencha 'arquivos' e 'o_que_mudou' (e 'tentativas', se houve) em etapas.json.")
    if e.get("teste"):
        if assinatura(e) not in autorizados():
            return barrar(f"O teste de {e['id']} não foi autorizado neste computador. Confira o comando e rode: organizar.py testar {e['id']}")
        try:
            r = subprocess.run(e["teste"], shell=True, cwd=RAIZ, capture_output=True, stdin=subprocess.DEVNULL,
                               encoding="utf-8", errors="replace", timeout=540)
            falha = None if r.returncode == 0 else (r.stdout + r.stderr)[-3000:] or f"código {r.returncode}"
        except subprocess.TimeoutExpired:
            falha = "o teste passou de 9 minutos"
        if falha:
            return barrar(f"O teste de {e['id']} falhou. Corrija antes de avançar:\n{falha}")
        if e.get("validacao") == "automatica":
            return avisar(finalizar(d, e))
    e["status"] = "aguardando_validacao"
    salvar(d)
    return avisar(status(d))


def main(args):
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")
    cmd, valor = (args + ["", ""])[:2]
    if cmd == "hook-inicio":
        return hook_inicio()
    if cmd == "hook-fim":
        return hook_fim()
    if cmd == "preparar":
        ENT.mkdir(exist_ok=True)
        for nome in ("etapas.json", "tokens.json"):
            if not (ENT / nome).exists():
                shutil.copy(MODELOS / nome, ENT / nome)
        print(f"Pronto: {ENT}")
    elif cmd == "status":
        d = carregar()
        print(status(d))
        for e in d["etapas"]:
            print(f"  {e['id']:5} {e['status']:21} {e['nome']}")
        print("\n".join("ATENÇÃO: " + p for p in problemas(d)))
    elif cmd == "horas":
        print(json.dumps(horas.calcular(horas.pasta_transcricoes(RAIZ)), indent=2))
    elif cmd == "mapa":
        gerar_mapa(carregar())
        print(ENT / "mapa.html")
    elif cmd in ("ideia", "pendencia", "passo") and valor:
        d = carregar()
        if cmd == "passo":
            e = atual(d)
            if e is None:
                raise SystemExit("Nenhuma etapa aberta.")
            e["proximo_passo"] = valor
        else:
            d.setdefault("ideias" if cmd == "ideia" else "pendencias", []).append(
                {"texto": valor, "em": agora(), "durante": (atual(d) or {}).get("id")})
        salvar(d)
        print("Guardado. Voltando para a etapa atual." if cmd != "passo" else "Próximo passo registrado.")
    elif cmd in ("iniciar", "testar", "concluir") and valor:
        d = carregar()
        e = achar(d, valor)
        if problemas(d):
            raise SystemExit("\n".join(problemas(d)))
        if cmd == "iniciar":
            if atual(d):
                raise SystemExit(f"{atual(d)['id']} ainda está aberta. Conclua antes de iniciar {valor}.")
            if e not in prontas(d):
                raise SystemExit(f"{valor} já foi concluída ou depende de etapa não concluída.")
            if not e.get("criterio"):
                raise SystemExit(f"Defina o 'criterio' de {valor}: como saber que ficou pronta?")
            e["status"] = "em_andamento"
            salvar(d)
            print(status(d))
        elif cmd == "testar":
            if e["status"] not in ATIVOS:
                raise SystemExit(f"{valor} não está aberta.")
            if e.get("teste"):
                autorizar(e)
            e["status"] = "em_teste"
            salvar(d)
            print(f"{valor} será verificada ao fim da resposta.")
        else:
            if e["status"] != "aguardando_validacao":
                raise SystemExit(f"{valor} está em '{e['status']}'. Só conclui depois do teste e do ok da pessoa.")
            print(finalizar(d, e))
    else:
        print(__doc__)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
