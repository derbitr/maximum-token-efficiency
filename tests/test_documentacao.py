"""Confere o exemplo do GitHub e a tabela principal com os registros das sessões."""
import json
import re
import unittest
import xml.etree.ElementTree as ET

from laboratorio.avaliar_v2 import BASE as EXPERIMENTOS, arquivos, resumo, revisar

BASE = EXPERIMENTOS.parent


def ler(nome):
    return (BASE / nome).read_text(encoding="utf-8")


class Documentacao(unittest.TestCase):
    def test_acesso_direto_a_skill(self):
        from html import unescape
        pagina = ler("docs/index.html")
        self.assertLess(pagina.index('id="copy"'), pagina.index('id="desafios"'))
        self.assertLess(pagina.index('download="SKILL.md"'), pagina.index('id="desafios"'))
        material = unescape(re.search(r"<textarea[^>]*>(.*?)</textarea>", pagina, re.S)[1])
        prompt, skill = material.split("--- Início do material para análise (SKILL.md) ---\n")
        original = ler("README.md").split("Abrir o prompt para copiar")[1].split("```text\n")[1].split("\n```")[0]
        self.assertEqual(prompt.strip(), original.replace("que anexei.", "incluída abaixo."))
        self.assertEqual(skill, ler("skills/eficiencia-de-tokens/SKILL.md"))
        totais = resumo(revisar(*arquivos("confirmacao")))
        for modo in ("sem", "v2"):
            dados = totais[modo]
            tokens = format(dados["total"], ",").replace(",", ".")
            self.assertIn(f"<td>{dados['contrato']} de 6</td><td>{tokens}</td>", pagina)

    def test_desafios_no_navegador(self):
        pagina = ler("docs/index.html")
        self.assertLess(len(pagina.encode()), 16 * 1024)
        self.assertNotRegex(pagina, r"(?i)\bsrc=|@import|fetch\(|https?://(?!github.com/|www.w3.org/)")
        linhas = ler("exemplos/politica.txt").splitlines()
        for numero in (1, 2, 3, 4, 10, 11, 12):
            self.assertIn(f"<span>{numero:02}</span>{linhas[numero - 1]}<", pagina)
        protocolo, _, _, _ = arquivos("confirmacao")
        fontes = protocolo["casos"]["6"]["fontes"]
        sequencias = re.findall(r'class="trace"[^>]*>(.*?)</div>', pagina)
        self.assertEqual(len(sequencias), 2)
        for chave, trecho in zip(("mudancas", "log"), sequencias):
            registros = map(json.loads, fontes[chave].splitlines())
            estados = [r["estado"] for r in registros if r["id"] == "A"]
            self.assertEqual(re.findall(r"<b[^>]*>(.)</b>", trecho), estados)
        totais = resumo(revisar(*arquivos("confirmacao")))
        ganho = format(1 - totais["v2"]["total"] / totais["sem"]["total"], ".2%").replace(".", ",")
        self.assertIn(ganho + " menos tokens", pagina)

    def test_log_e_figura(self):
        protocolo, gabaritos, _, _ = arquivos("confirmacao")
        original = ler("exemplos/lote-93.jsonl")
        fontes = protocolo["casos"]["6"]["fontes"]
        self.assertEqual(original.splitlines(), fontes["log"].splitlines())
        figura = ET.parse(BASE / "midia/lote-93.svg").getroot()
        descricao = figura.findtext("{*}desc")
        self.assertTrue(figura.findtext("{*}title"))
        for dados, vezes in [(original, 5), (fontes["mudancas"], 2)]:
            estados = [e["estado"] for e in map(json.loads, dados.splitlines()) if e["id"] == "A"]
            self.assertEqual(estados.count("A"), vezes)
            self.assertIn(" ".join(estados), descricao)
        self.assertEqual(gabaritos["6"]["ocorrencias"], 5)

    def test_escopo_da_pergunta_de_abertura(self):
        log = list(map(json.loads, ler("exemplos/lote-93.jsonl").splitlines()))
        registros = [e for e in log if e["estado"] == "A"]
        processo = [e for e in registros if e["id"] == "A"]
        self.assertEqual((len(processo), len(registros)), (5, 14))
        abertura = ler("README.md").partition("![")[0].replace("**", "")
        self.assertIn("processo A", abertura)
        self.assertIn("estado A", abertura)
        self.assertIn("Eram 5", abertura)

    def test_comparacao_de_consumo_e_custo(self):
        totais = resumo(revisar(*arquivos("confirmacao")))
        guia = ler("README.md")
        for controle in ("sem", "v1"):
            for chave in ("total", "usd"):
                variacao = totais["v2"][chave] / totais[controle][chave] - 1
                porcentagem = f"{abs(variacao):.2%}".replace(".", ",")
                if chave == "total":
                    sentido = "menos" if variacao < 0 else "mais"
                    trecho = f"{porcentagem} {sentido} tokens"
                elif variacao < 0:
                    trecho = f"custo estimado caiu {porcentagem}"
                else:
                    trecho = f"custo estimado foi {porcentagem} maior"
                referencia = "agente sem skill" if controle == "sem" else "gastar menos que a skill inicial"
                paragrafo = next(p for p in guia.split("\n\n") if referencia in p and "custo estimado" in p)
                self.assertIn(trecho, paragrafo.replace("**", ""))

    def test_tokens_por_entrega_completa(self):
        from decimal import Decimal, ROUND_HALF_UP
        totais = resumo(revisar(*arquivos("confirmacao")))
        taxas = [Decimal(totais[m]["total"]) / totais[m]["contrato"]
                 for m in ("sem", "v1", "v2")]
        valores = [format(t.quantize(Decimal("1"), rounding=ROUND_HALF_UP), ",").replace(",", ".")
                   for t in taxas]
        guia = ler("README.md").replace("**", "")
        self.assertIn("| Tokens, arredondados | " + " | ".join(valores) + " |", guia)
        ganho = format(1 - taxas[2] / taxas[0], ".2%").replace(".", ",")
        self.assertIn(ganho + " menos tokens por entrega completa que o agente sem skill", guia)

    def test_desafio_e_licenca(self):
        guia = ler("README.md")
        desafio = guia.split("## O desafio de 12 linhas", 1)[1].split("<details>", 1)[0]
        self.assertIn("(exemplos/politica.txt)", desafio)
        self.assertIn("(docs/uso.md#3-confira-o-resultado)", desafio)
        self.assertEqual(len(ler("exemplos/politica.txt").splitlines()), 12)
        self.assertIn("[licença MIT](LICENSE)", guia)
        self.assertTrue(ler("LICENSE").startswith("MIT License"))

    def test_mesma_pergunta_no_desafio_e_no_guia(self):
        desafio = ler("README.md").split("## O desafio de 12 linhas", 1)[1]
        guia = ler("docs/uso.md").split("## 3. Confira o resultado", 1)[1]
        def pergunta(texto):
            return texto.split("```text", 1)[1].split("```", 1)[0].strip()

        self.assertIn("lote 47", pergunta(desafio))
        self.assertEqual(pergunta(desafio), pergunta(guia))
        self.assertIn("#antes-de-instalar", desafio)
        self.assertIn("skills/eficiencia-de-tokens/SKILL.md", desafio)

    def test_demonstracao_no_readme(self):
        guia = ler("README.md")
        self.assertIn('src="midia/lua.svg"', guia)
        ET.parse(BASE / "midia/lua.svg")
        self.assertIn("](midia/teste.gif)", guia)
        with (BASE / "midia/teste.gif").open("rb") as arquivo:
            self.assertEqual(arquivo.read(6), b"GIF89a")
        self.assertNotIn("](midia/RTK-75-arquivos.mp4)", guia)
        self.assertIn("DeepSeek V4.1 Flash", guia)

    def test_resultados_publicados(self):
        sessoes = revisar(*arquivos("confirmacao"))
        totais = resumo(sessoes)
        inicio = ler("README.md").replace("**", "")
        caso = ler("docs/caso-93.md")
        modos = ("sem", "v1", "v2")
        for titulo, chave, unidade in [
            ("Entregas completas", "contrato", "/6"),
            ("Decisões corretas sobre a publicação", "decisao", "/6"),
            ("Contagens corretas nos casos que as pediam", "contagens", "/3"),
            ("Tokens de entrada e saída", "total", ""),
            ("Chamadas ao modelo", "chamadas", ""),
        ]:
            valores = [f"{totais[m][chave]:,}".replace(",", ".") + unidade for m in modos]
            self.assertIn("| " + " | ".join([titulo, *valores]) + " |", inicio)
        for linha in sessoes:
            if linha["caso"] == "6":
                valor = f"{linha['total']:,}".replace(",", ".")
                nome = {"sem": "Sem skill", "v1": "Skill inicial", "v2": "Skill atual"}[linha["modo"]]
                self.assertIn(f"| {nome} | {valor} |", inicio)
                self.assertIn(f"| {valor} |", next(l for l in caso.splitlines() if l.startswith(f"| {nome} |")))

    def test_ancoras_e_secoes(self):
        for doc in [BASE / "README.md", *BASE.glob("docs/*.md")]:
            texto = doc.read_text(encoding="utf-8")
            self.assertEqual(texto.count("<details>"), texto.count("</details>"), doc)
            for nome, ancora in re.findall(r"\]\(([^)#:]*)#([^)]+)\)", texto):
                alvo = doc.parent / nome if nome else doc
                titulos = re.findall(r"^#+ (.+)$", alvo.read_text(encoding="utf-8"), re.M)
                self.assertIn(ancora, [re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-")
                                      for t in titulos], doc)


    def test_skill_distribuida_confere_com_rodada_b(self):
        protocolo, _, _, candidata = arquivos("confirmacao")
        instalada = ler("skills/eficiencia-de-tokens/SKILL.md")
        self.assertEqual(instalada, candidata)
        self.assertTrue(instalada.startswith("---\nname: eficiencia-de-tokens\n"))
        from hashlib import sha256
        for nome, conteudo in [("v2", instalada), ("v1", ler("experimento/autonomia/v1.md"))]:
            self.assertEqual(sha256(conteudo.encode()).hexdigest(), protocolo["hashes"][nome])

    def test_sequencia_e_evidencia_do_piloto(self):
        from laboratorio.auditar_agentes import conferir, somar
        guia = ler("README.md")
        marcos = ["RTK", "ferramentas em Python", "piloto de quatro tarefas", "skill inicial",
                  "regra de parada", "skill atual", "| Teste com DeepSeek"]
        self.assertNotRegex(guia, r"\bV[12]\b")
        posicoes = [guia.index(m) for m in marcos]
        self.assertEqual(posicoes, sorted(posicoes))
        piloto = conferir()
        for modo in ("com", "sem"):
            totais = somar(piloto, modo)
            self.assertIn(format(totais["total"], ",").replace(",", "."), guia)
            self.assertEqual(totais["contrato"], 3)

    def test_compatibilidade_antes_de_instalar(self):
        guia = ler("README.md")
        inicio = guia.index("## Antes de instalar")
        prompt = guia.index("```text", inicio)
        instalar = guia.index("](docs/uso.md)")
        self.assertLess(guia.index("[!WARNING]"), prompt)
        self.assertLess(prompt, instalar)
        self.assertLess(guia.index("#antes-de-instalar"), guia.index("| Teste com DeepSeek"))
        self.assertLess(prompt, guia.index("[siga o guia de instalação e teste]"))
        pedido = guia[prompt:guia.index("```", prompt + 3)].casefold()
        for termo in ("modo de leitura", "destrutivo", "semelhante", "implementável",
                      "risco", "semelhança", "viabilidade", "0 a 10", "minha aprovação"):
            self.assertIn(termo, pedido)

    def test_paineis_e_requisitos_no_lugar_indicado(self):
        self.assertTrue((BASE / "laboratorio/requirements.txt").is_file())
        self.assertEqual({p.name for p in (BASE / "paineis").glob("*.html")},
                         {"agentes.html", "comparativo.html", "demo.html"})
        for p in (BASE / "paineis").glob("*.html"):
            self.assertIn("paineis/" + p.name, ler("docs/uso.md"))
            pagina = p.read_text(encoding="utf-8")
            for href in re.findall(r'<(?:a|img|script|link)\s+[^>]*(?:href|src)="([^"]+)"', pagina):
                if href.startswith(("https://", "#")):
                    continue
                alvo = (p.parent / href.partition("#")[0]).resolve()
                self.assertTrue(alvo.is_relative_to(BASE) and alvo.is_file(), (p, href))
        self.assertIn("-m laboratorio.verificar", ler(".github/workflows/testes.yml"))
