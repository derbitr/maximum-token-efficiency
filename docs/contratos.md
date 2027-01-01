# Integrar o adaptador e conferir o resultado

[Guia de uso](uso.md) · [Início](../README.md) · [Adaptador](../ferramentas/adaptador.py) · [Rotas de leitura](../ferramentas/contexto.py) · [Testes do guia](../tests/test_contrato.py)

## Onde termina a responsabilidade do adaptador

O cliente envia um pedido. O adaptador compara a forma exata com cinco opções e devolve uma proposta. Cabe ao cliente conferir a autorização para o diretório e decidir se executa os argumentos. A confirmação da cobertura dos nomes é outra etapa.

- **Proposta** — `python3 ferramentas/adaptador.py` lê um documento JSON de stdin. Para passar os argumentos diretamente, use `python3 ferramentas/adaptador.py git diff --stat`. Os dois modos funcionam sem o binário RTK.
- **Consulta ao hook** — `python3 ferramentas/adaptador.py --codex` recebe um evento `PreToolUse`. O processo consulta `rtk hook codex`, com limite de três segundos, e só propõe a reescrita esperada. A operação sugerida fica a cargo do cliente. Nesse modo, use a lista `argv`, que mantém o caminho do RTK em um único elemento mesmo com espaços. A string `proposta` conserva a apresentação POSIX por compatibilidade. Não a envie ao PowerShell ou ao cmd. A interface neutra continua entregando a lista em `proposta`.
- **Leitura** — `python3 ferramentas/contexto.py nomes resultados` emite uma string JSON por entrada do diretório. Essa rota oferece formato estável para automação. A rota `conferir` pode devolver texto do RTK ou apenas nomes em JSONL.

## Como interpretar uma resposta

Os testes executam o adaptador com o texto de cada campo `entrada` abaixo. O campo `codigo` é o código de saída do processo. O campo `saida` representa o valor JSON de stdout.

```json
[
  {"entrada":"{\"argv\":[\"ls\",\"-la\"]}","codigo":0,"saida":{"original":["ls","-la"],"proposta":["rtk","ls","-la"],"executado":false}},
  {"entrada":"{\"command\":\"git status\"}","codigo":0,"saida":{"original":["git","status"],"proposta":["rtk","git","status"],"executado":false}},
  {"entrada":"{\"command\":\"git status --short\"}","codigo":0,"saida":null},
  {"entrada":"{\"command\":\"ls\",\"argv\":[\"ls\"]}","codigo":0,"saida":null},
  {"entrada":"{\"command\":\"ls\",\"command\":\"git status\"}","codigo":1}
]
```

1. Leia o código de saída antes de interpretar stdout. Um erro de leitura pode deixar stdout vazio. A descrição segue por stderr.
2. Com código zero e `null`, encerre a tentativa sem executar uma substituição. Uma proposta também exige decisão do cliente. Mantenha a lista de argumentos separada.
3. Se a pergunta exige todos os nomes, trate a triagem como parcial até conferir o inventário. A presença de um nome no texto não valida permissões, datas ou conteúdo.

## Quando a recuperação falha

| Sinal | O que aconteceu | Ação |
|---|---|---|
| Aviso de corte | Parte da resposta ficou no cache | Na pasta de teste, use `python3 ferramentas/contexto.py conferir resultados` para iniciar uma leitura completa |
| Aviso com JSONL | O formato, os nomes ou o complemento impediram a comprovação pelo RTK | Confira se o pedido exige apenas nomes. Se precisar de metadados, faça a leitura apropriada |
| Diretório mudou | A comparação das duas listagens detectou conjuntos diferentes | Repita com uma cópia estável. Troca de conteúdo sob o mesmo nome passa despercebida |
| Termo ausente | A busca literal não achou o trecho | Confira o termo e o documento de origem. A janela cobre duas linhas de cada lado |

Quando a recuperação é bem-sucedida, `conferir` mantém o aviso do corte original e anexa as linhas recuperadas. O aviso registra a primeira leitura. Para obter uma lista de nomes sem marcadores, use `nomes`.

## Buscar trechos em arquivos grandes

A busca literal lê o arquivo linha a linha. Por padrão, inclui até duas linhas antes e duas depois de cada ocorrência. Janelas sobrepostas se unem. As comparações ignoram caixa e aceitam composições Unicode equivalentes. A saída conserva os caracteres originais e a posição das linhas. Se você exigir dois termos com `--tambem` e faltar um deles, o programa para sem imprimir uma resposta parcial.

Na raiz do pacote, rode `python3 -B -S -m laboratorio.medir_leitura`. O ensaio cria 100 mil linhas e procura duas ocorrências afastadas. Na [execução registrada](../resultados/leitura.json), o pico de alocações do Python ficou em 14.389.325 bytes ao materializar o texto e separá-lo em linhas, contra 26.610 bytes na leitura progressiva. Os dois caminhos entregaram as mesmas dez linhas. A medida usa `tracemalloc` e varia por máquina e versão. Não representa memória total do processo, tempo de execução ou custo de uma IA. Quando quase todas as linhas correspondem à busca, o próprio resultado pode crescer até o tamanho do documento.

## Eventos com precisão decimal

`python3 ferramentas/contexto.py eventos < exemplos/estados.jsonl` produz três estados, A, B e A. A segunda ocorrência consecutiva de A desaparece. A memória cresce com o número de identificadores distintos e o tamanho do último registro de cada um.

Um caso de regressão usava `0.1` e `0.10000000000000001`. A conversão para ponto flutuante fundia as leituras. Agora o filtro preserva o texto dos números decimais e exponenciais inclusive em listas aninhadas. Por precaução, `1.0` e `1.00` também geram dois registros. A ordem de campos de objetos é normalizada. A ordem dos elementos de uma lista continua significativa.

Cada linha precisa ter um `id` textual preenchido. Chaves repetidas e valores fora do intervalo finito aceito interrompem o processo. Linhas anteriores podem ter sido emitidas. Se o consumidor exigir um lote indivisível, mantenha a saída em uma área temporária e só a promova após código zero.

## Conferência offline

Na raiz extraída, rode `python3 -B -S -m unittest tests.test_contrato -v`. O teste lê os exemplos deste guia, executa cada um em processo separado, verifica os links locais e testa a preservação dos decimais. Para conferir a amostra de 75 arquivos use `python3 -m laboratorio.verificar`. Veja [como repetir a medição](laboratorio.md#repetir-o-teste) para obter os pré-requisitos da contagem de tokens.
