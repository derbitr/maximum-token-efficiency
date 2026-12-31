# Maximum Token Efficiency

**Quanto contexto um agente pode descartar antes de mudar a resposta?**

Ao estudar orquestração de agentes, fiz um teste. Entreguei a mesma tarefa a três sessões independentes. Todas descobriram que o processo voltou ao estado A. Só uma acertou quantos registros havia nesse estado.

[Reproduzir o caso](docs/caso-93.md) · [Escolher uma skill](docs/uso.md) · [Ver as 36 sessões](docs/v2.md) · [Baixar o projeto](https://github.com/derbitr/maximum-token-efficiency/archive/refs/heads/main.zip)

[![No lote 93, o log original tem cinco registros em A. O resumo mostra duas entradas em A.](midia/lote-93.svg)](docs/caso-93.md)

O filtro de mudanças funcionou. A armadilha estava na pergunta. Para reconstruir o caminho do processo, `A → C → B → A` basta. Para contar ocorrências, o agente precisa do log original ou de uma contagem exata.

<details>
<summary><strong>Que fonte cada agente escolheu?</strong></summary>

No lote 93, a versão sem skill e a V1 consultaram a lista de mudanças e responderam **2**. A V2 consultou os eventos originais e respondeu **5**. Os três acertaram a decisão de liberar o lote.

| Condição | Tokens da sessão | Acertou a contagem? |
|---|---:|---|
| Sem skill | 7.124 | Não |
| V1 | 10.306 | Não |
| V2 revisada | 3.760 | Sim |

[Conferir a tarefa, as consultas e o gabarito](docs/caso-93.md)

</details>

## O que construí

Comecei pelo [RTK](https://github.com/rtk-ai/rtk), uma ferramenta externa que reduz a saída do terminal. Pedi a lista de 75 arquivos. O resumo mostrou 50 e ofereceu um comando para recuperar os demais. Sobrava uma pergunta para o próximo agente. Como saber se ele já tinha evidência suficiente para parar?

Implementei a conferência dos nomes, a busca de trechos com exceções e o filtro de estados por processo em [Python](contexto.py). Depois reuni os critérios de leitura, parada e passagem de contexto em uma skill de Markdown. Ela pode ser usada sem o RTK.

**Quer usar só a skill?** Copie o Markdown da versão escolhida. Python, RTK e os painéis são opcionais. Para usar os scripts, veja [quais arquivos levar](docs/uso.md#quais-arquivos-preciso-copiar).

## Qual versão eu usaria?

**Para uma revisão com vários campos obrigatórios, eu começaria pela [V2 revisada](experimento/confirmacao/candidata.md).** Ela foi a única que entregou os seis casos completos nesta rodada. A [V1](skills/eficiencia-de-tokens/SKILL.md) continua como padrão do pacote e teve o menor consumo total. Em uma das sessões, a V1 devolveu um objeto vazio e falhou antes de consultar os dados.

| Rodada B · OpenDesign | Sem skill | V1 | V2 revisada |
|---|---:|---:|---:|
| Entregas completas | 5/6 | 4/6 | **6/6** |
| Tokens de entrada e saída | 43.411 | **32.730** | 36.796 |
| Chamadas ao modelo | 12 | 13 | 13 |

A V2 usou **15,24% menos tokens que o controle sem skill** e **12,42% mais que a V1**. Os agentes escolheram entre dez leituras de dados fictícios. Houve uma sessão por condição em cada caso. A amostra é pequena. A V2 acertou mais casos, mas ficou acima do consumo e do custo estimado da V1. Por isso, ainda não atingiu o critério para substituir a versão padrão.

[Como usar e trocar de versão](docs/uso.md) · [Custos, falhas e critérios](docs/v2.md) · [Primeiro piloto](docs/agentes.md)

## Quanto cada ferramenta economizou?

Em um ensaio separado, fixei os comandos e contei apenas o texto que a ferramenta Bash do DeepSeek Harness devolveu. Mantive as mesmas perguntas e conferi a presença dos 75 nomes, da aprovação e da suspensão, além das 12 mudanças em ordem.

| Tokens de retorno | Leitura integral | RTK na listagem com recuperação | RTK e scripts |
|---|---:|---:|---:|
| Inventário | 1.842 | 917 | 917 |
| Relatório de 900 linhas | 7.205 | 7.205 | 103 |
| 120 eventos | 1.560 | 1.560 | 120 |
| **Total** | **10.607** | **9.682** | **1.140** |

A redução de **89,25%** vale para esses retornos. Só a seleção dos trechos retirou 7.102 tokens. Na mesma amostra, usar `ls -1A` com os scripts de trechos e eventos chegou a **673 tokens**. Um controle com comandos nativos ajustados ao formato chegou a 710. Se só preciso de nomes simples, prefiro a primeira opção. O caminho com RTK mostra como conferir uma listagem já resumida. [Veja por que a ordem dos campos importa](docs/harness.md).

<details>
<summary><strong>O que muda se eu incluir os comandos e as instruções?</strong></summary>

Com o tokenizador `o200k_base`, os três guias históricos somam 1.182 tokens, a V1 tem 396 e a V2 revisada tem 183. Ao somar comandos e uma leitura da V1, a comparação passa a **10.618 contra 1.571 tokens**, diferença de **85,20%**. Essa simulação exclui o histórico, o raciocínio, o cache e a resposta do modelo. As sessões reais estão na tabela anterior.

</details>

<details>
<summary><strong>Por que o vídeo mostra 50,27% de redução?</strong></summary>

Esta é a [captura original do vídeo](resultados/medidas.json). A listagem detalhada do novo ensaio variou em dois tokens por incluir metadados variáveis.

| Caminho | Tokens de texto | Nomes vistos | O que preserva |
|---|---:|---:|---|
| `ls -la` | 1.844 | 75 | Listagem detalhada usada como referência |
| `rtk ls -la` | 617 | 50 | Triagem com aviso de corte |
| `rtk recall`, só o complemento | 300 | 25 | Nomes omitidos na primeira resposta |
| Resumo + complemento | **917** | **75** | Todos os nomes e os campos mantidos pelo RTK |
| `ls -1A` | **450** | **75** | Nomes simples da amostra, um por linha |
| `contexto.py nomes` | 525 | 75 | Strings JSON, inclusive para nomes com quebras de linha |

A comparação principal é `(1 − 917 / 1.844) × 100 = 50,27%` menos tokens de texto com todos os nomes presentes. O ganho é específico desta pergunta. Datas e proprietário não aparecem da mesma forma nas saídas. Para conferir permissões, metadados ou horários, preserve os campos necessários.

</details>

[Vídeo de 31 segundos](midia/RTK-75-arquivos.mp4) · [Método das 11 rotas](docs/harness.md) · [Integração por JSON](docs/contratos.md)

## Experimente em um minuto

**Com acesso ao repositório privado**, abra o [caso 93](docs/caso-93.md) ou extraia o [ZIP](https://github.com/derbitr/maximum-token-efficiency/archive/refs/heads/main.zip) e abra `agentes.html` no navegador. Escolha a rodada B, caso 6. Depois veja o caso 2, em que a V2 gastou mais que as outras opções. Os três painéis funcionam offline.

**Com Python 3.10 ou superior**, execute na raiz da pasta extraída. O primeiro comando mostra os dados da listagem. O segundo confere as 36 sessões salvas, sem chamar o modelo.

```bash
python3 -B -S contexto.py demo
python3 -B -S -m laboratorio.avaliar_v2
```

[Guia de leitura e testes](docs/uso.md) · [Reproduzir as medições](docs/laboratorio.md) · [Fluxo de testes do GitHub](.github/workflows/testes.yml)

## E quando outro agente retoma o trabalho?

O [exemplo de política](exemplos/politica.txt) permite salvar uma nota curta e verificável.

> Lote 47 bloqueado. A aprovação local da linha 2 está suspensa pela regra geral das linhas 11 e 12. Antes de liberar, conferir a revisão da política e procurar o parecer final da auditoria.

Uma semana depois, como o próximo agente descobre se essa decisão ainda vale? Essa é a pergunta que liga eficiência de contexto à memória de agentes.

## Acesso e uso

Esta edição está em revisão privada. Os links do GitHub e do ZIP exigem uma conta com acesso ao projeto. A licença de redistribuição do material autoral ainda está em aberto. O [RTK](https://github.com/rtk-ai/rtk) é um projeto independente, com licença própria. O pacote usa o executável instalado pelo leitor nos testes de integração.
