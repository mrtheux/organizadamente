import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/organizadamente/scripts/organizar.py"


class Organizar(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.p = Path(self.t.name).resolve() / "proj"; self.p.mkdir()
        self.env = {**os.environ, "HOME": self.t.name, "USERPROFILE": self.t.name}
        self.env.pop("CLAUDE_PROJECT_DIR", None)
        self.r("preparar")

    def r(self, *a, entrada=""):
        return subprocess.run([sys.executable, str(SCRIPT), *a], cwd=self.p, env=self.env, input=entrada,
                              capture_output=True, encoding="utf-8")

    def fim(self, repetido=False):
        return self.r("hook-fim", entrada=json.dumps({"stop_hook_active": repetido}))

    def dados(self): return json.loads((self.p / ".entrega/etapas.json").read_text(encoding="utf-8"))
    def grava(self, d): (self.p / ".entrega/etapas.json").write_text(json.dumps(d), encoding="utf-8")

    def etapas(self, teste="exit 0", validacao="automatica"):
        d = self.dados()
        base = dict(status="pendente", criterio="abre", arquivos=["a.py"], o_que_mudou=["criado"])
        d["etapas"] = [dict(base, id="E01", nome="Base", depende_de=[], teste=teste, validacao=validacao),
                       dict(base, id="E02", nome="Topo", depende_de=["E01"], teste=None, validacao="manual")]
        self.grava(d)

    def test_ordem_e_uma_por_vez(self):
        self.etapas()
        self.assertNotEqual(self.r("iniciar", "E02").returncode, 0)
        self.assertEqual(self.r("iniciar", "E01").returncode, 0)
        self.assertNotEqual(self.r("iniciar", "E01").returncode, 0)

    def test_automatica_conclui_e_gera_arquivos(self):
        self.etapas(); self.r("iniciar", "E01"); self.r("testar", "E01")
        r = self.fim()
        self.assertEqual(r.returncode, 0); self.assertIn("Feito\n  - E01", json.loads(r.stdout)["systemMessage"])
        self.assertEqual(self.dados()["etapas"][0]["status"], "concluida")
        for f in ("mapa.html", "handoff.md"): self.assertTrue((self.p / ".entrega" / f).exists())

    def test_falha_barra_uma_vez_sem_loop(self):
        self.etapas("exit 1"); self.r("iniciar", "E01"); self.r("testar", "E01")
        self.assertEqual(self.fim().returncode, 2)
        self.assertEqual(self.fim(True).returncode, 0)
        self.assertEqual(self.dados()["etapas"][0]["status"], "em_teste")

    def test_manual_espera_ok(self):
        self.etapas(None, "manual"); self.r("iniciar", "E01")
        self.assertNotEqual(self.r("concluir", "E01").returncode, 0)
        self.r("testar", "E01"); self.assertIn("Para decidir\n  - E01", json.loads(self.fim().stdout)["systemMessage"])
        self.assertEqual(self.r("concluir", "E01").returncode, 0)

    def test_repositorio_clonado_nao_executa(self):
        self.etapas("echo x > invadiu.txt"); d = self.dados(); d["etapas"][0]["status"] = "em_teste"; self.grava(d)
        self.assertEqual(self.fim().returncode, 2)
        self.assertFalse((self.p / "invadiu.txt").exists())

    def test_ideia_nao_muda_etapa(self):
        self.etapas(); self.r("iniciar", "E01"); self.r("ideia", "modo escuro")
        d = self.dados()
        self.assertEqual(d["ideias"][0]["texto"], "modo escuro"); self.assertEqual(d["etapas"][0]["status"], "em_andamento")
        self.assertIn("E01", self.r("hook-inicio").stdout)

    def test_mais_recente_com_fusos_misturados(self):
        self.etapas(); d = self.dados()
        self.env["TZ"] = "America/Sao_Paulo"
        d["etapas"][0].update(status="concluida", concluida_em="2026-01-10T13:48:00.534Z")
        d["etapas"][1].update(status="concluida", concluida_em="2026-01-10T11:06")
        self.grava(d)
        if os.name != "nt": self.assertIn("Feito\n  - E02", self.r("status").stdout)

    def test_circular(self):
        self.etapas(); d = self.dados(); d["etapas"][0]["depende_de"] = ["E02"]; self.grava(d)
        self.assertIn("circular", self.r("status").stdout)

    def test_horas(self):
        sys.path.insert(0, str(SCRIPT.parent)); import horas
        hs = [("user", "15:00"), ("assistant", "15:05"), ("user", "15:20"), ("user", "17:00")]
        (self.p / "s.jsonl").write_text("\n".join(json.dumps({"type": t, "timestamp": f"2026-01-10T{h}:00Z"}) for t, h in hs))
        self.assertEqual(horas.calcular(self.p)["total"], {"ia": 0.08, "usuario": 0.25})

    def test_projeto_sem_entrega_fica_em_silencio(self):
        import shutil; shutil.rmtree(self.p / ".entrega")
        self.assertEqual(self.fim().returncode, 0); self.assertEqual(self.r("hook-inicio").stdout, "")


if __name__ == "__main__":
    unittest.main()
