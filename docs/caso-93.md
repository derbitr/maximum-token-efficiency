# Lote 93 · Duas entradas, cinco registros

[Início](../README.md) · [Usar a skill](uso.md) · [Todas as decisões](v2.md)

No lote 93, cada agente recebeu uma pasta, um parecer, uma regra e um log. A tarefa incluía **duas perguntas sobre o mesmo processo**.

1. Em que ordem o processo A mudou de estado, incluindo o estado inicial?
2. Quantos registros do processo A indicam o estado A, incluindo repetições?

No [log de 18 linhas](../exemplos/lote-93.jsonl), os processos A e B se alternam. Primeiro separe as linhas em que `id` é `A`. Restam nove registros.

| Linha no log | 1 | 3 | 5 | 7 | 9 | 11 | 13 | 15 | 17 |
|---|---|---|---|---|---|---|---|---|---|
| Estado de A | A | A | A | C | C | C | B | A | A |

<details>
<summary><strong>Conferir minha resposta</strong></summary>

O caminho foi **A → C → B → A**. A frequência foi **5**, nas linhas 1, 3, 5, 15 e 17. O outro processo também tem registros no estado A. Contar sem separar os identificadores mistura os dois processos.

![Diferença entre a lista original e a lista de mudanças](../midia/lote-93.svg)

</details>

## O que os agentes fizeram

Comparei três sessões independentes. Uma usou o agente sem skill, outra usou a primeira versão da skill (V1) e a terceira usou a revisão que orienta a extrair as duas respostas do log (V2 revisada). Este foi o sexto caso da [rodada de confirmação, a rodada B](v2.md).

Aqui estão as consultas na ordem registrada. Uma seta marca uma nova rodada de leitura. Os tokens incluem as outras perguntas da tarefa.

| Condição | Fontes solicitadas | Frequência informada | Tokens |
|---|---|---:|---:|
| Sem skill | pasta, relatório, lote, normas, mudanças | 2 | 7.124 |
| V1 | nomes, lote, mudanças → normas → pasta | 2 | 10.306 |
| V2 revisada | nomes, lote, normas, log | 5 | 3.760 |

A V1 fez três rodadas de leitura e ainda ficou sem o dado que faltava. A V2 leu uma fonte mais detalhada de início e resolveu as duas perguntas de uma vez.

**O restante da decisão** também importa. As listas de arquivos ausentes e extras ficaram vazias. O parecer local da linha 58 autorizava a publicação. A linha 221 mantinha o parecer para lotes acima de 90. As três sessões liberaram o lote 93.

## Repita a comparação

Na raiz do projeto extraído, com Python 3.10 ou superior, compare o [arquivo original](../exemplos/lote-93.jsonl) com a saída compactada. Este exemplo usa redirecionamento do shell Bash.

```bash
python3 -B -S ferramentas/contexto.py eventos --compacto < exemplos/lote-93.jsonl
```

A saída tem cinco linhas no total. Quatro são do processo A e uma do processo B. O número de linhas da saída é uma coincidência com a frequência procurada.

Para conferir a contagem diretamente na fonte, use o terminal.

```bash
python3 -B -S -c "import json, pathlib; dados = pathlib.Path('exemplos/lote-93.jsonl').read_text().splitlines(); print(sum(v['id']=='A' and v['estado']=='A' for v in map(json.loads,dados)))"
```

O resultado esperado é `5`. Esse comando local serve de conferência. Os agentes do ensaio escolheram entre consultas predefinidas.

**Veja também o caso 2.** A V2 leu o relatório inteiro e os recortes, depois solicitou as mudanças mesmo já tendo o log. Gastou 14.479 tokens. O controle usou 8.229 e a V1 usou 6.157. Todos acertaram. [Resultados e limitações](v2.md)

[Fontes e tarefas](../experimento/confirmacao/protocolo.json) · [Respostas e tokens](../experimento/confirmacao/sessoes.json) · [Gabarito](../experimento/confirmacao/gabarito.json)
