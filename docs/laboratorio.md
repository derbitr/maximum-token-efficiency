# Laboratório de eficiência de tokens

[Guia de uso](uso.md) · [Voltar ao estudo](../README.md) · [Comparar as rotas](harness.md) · [Usar a skill](../skills/eficiencia-de-tokens/SKILL.md)

Execute os comandos na raiz do projeto extraído. Os ensaios usam dados sintéticos. O [RTK original](https://github.com/rtk-ai/rtk) é uma dependência externa para os testes de terminal. A skill e os testes offline funcionam sem o binário.

## Quanto custou recuperar os 25 nomes?

Na [captura usada no vídeo](../resultados/medidas.json), a primeira listagem do RTK exibiu 50 de 75 nomes. Confira se a comparação responde à sua pergunta antes de escolher a saída mais curta.

| Caminho | Tokens de texto | Nomes vistos | O que preserva |
|---|---:|---:|---|
| `ls -la` | 1.844 | 75 | Listagem detalhada usada como referência |
| `rtk ls -la` | 617 | 50 | Triagem com aviso de corte |
| `rtk recall`, só o complemento | 300 | 25 | Nomes omitidos na primeira resposta |
| Resumo + complemento | **917** | **75** | Todos os nomes e os campos mantidos pelo RTK |
| `ls -1A` | **450** | **75** | Nomes simples da amostra, um por linha |
| `ferramentas/contexto.py nomes` | 525 | 75 | Strings JSON, inclusive para nomes com quebras de linha |

A comparação principal é `(1 − 917 / 1.844) × 100 = 50,27%` menos tokens de texto com todos os nomes presentes. O ganho é específico desta pergunta. Datas e proprietário não aparecem da mesma forma nas saídas. Para conferir permissões, metadados ou horários, preserve os campos necessários.

A [coleta com o Harness](harness.md) registrou 1.842 tokens na referência detalhada, dois a menos que o vídeo. Datas e outros metadados da listagem podem variar. As duas medições são independentes.

## Uma melhoria local que não altera os tokens

Ler um arquivo inteiro para devolver duas janelas ainda consome memória local. A busca agora percorre as linhas e guarda as que entram no resultado. O [teste de 100 mil linhas](../laboratorio/medir_leitura.py) produziu as mesmas dez linhas nos dois métodos. O [guia de integração](../docs/contratos.md) distingue o pico de alocações do Python da quantidade de texto enviada ao agente.

## Como validar a cópia que você baixou

Na pasta extraída, use Python 3.10 ou superior. O primeiro comando confere as medições da listagem, os dados do painel de nomes e os links da página inicial. O segundo testa o código, inclusive falhas simuladas.

```bash
python3 -S -m laboratorio.verificar
python3 -S -m unittest -q
```

O resultado esperado é `Amostra consistente` e, ao fim dos testes, `OK`. Os avisos sobre recuperação indisponível e nomes especiais fazem parte dos testes. Esses dois comandos funcionam sem rede, sem RTK e sem bibliotecas adicionais.

| O que você quer conferir | Comando adicional | Requisitos |
|---|---|---|
| Os cinco comandos, o hook e o retorno dos 25 nomes | `python3 -m tests.integracao` | GNU ls, Git e RTK 1.2.0 com recuperação e hook disponíveis |
| A contagem dos textos distribuídos | `python3 -m laboratorio.verificar --tokens` | tiktoken e vocabulário o200k_base |
| A cobertura em pastas de 10 a 250 arquivos | `python3 -m laboratorio.cobertura` | Ambiente da [medição](#repetir-o-teste) |

A integração cria um repositório temporário e compara os cinco comandos originais com suas variantes RTK. Confere termos esperados e verifica se o estado do Git se manteve. Também consulta o hook com eventos fictícios. A saída do hook nunca é executada. O teste remove a pasta ao terminar. O RTK pode manter registros no próprio cache.

## Terminal ou agente de sua escolha

Com Python 3.10 ou superior, abra o terminal na raiz do projeto. Estas três ações usam só a biblioteca padrão, sem conta, chave ou cliente de IA.

```bash
python3 ferramentas/contexto.py demo
python3 ferramentas/contexto.py nomes resultados
python3 ferramentas/adaptador.py ls -la
```

No Windows use `py -3` no lugar de `python3` se necessário. A auditoria offline dispensa `ls`. Para novas medições com `laboratorio/medir.py` ou `tests/integracao.py`, use Linux com GNU ls. No Windows, a opção é um ambiente Linux no WSL com os executáveis instalados dentro dele. O alias `ls` do PowerShell não fornece o executável GNU. A demonstração HTML é a opção mais simples em outros ambientes.

Qualquer programa que troque JSON pelo terminal pode chamar `python3 ferramentas/adaptador.py` e enviar uma única solicitação pelo stdin.

```json
{"argv":["ls","-la"]}
```

Resposta esperada

```json
{"original":["ls","-la"],"proposta":["rtk","ls","-la"],"executado":false}
```

Também aceita `{"command":"git status"}`. Comandos permitidos são `ls`, `ls -la`, `git status`, `git diff --stat` e `git log --oneline -5`. Uma solicitação fora dessas formas devolve `null`. JSON malformado, chaves repetidas e números não finitos geram erro. Quem integra decide como obter autorização e executar os argumentos. O adaptador apenas sugere a operação.

## Repetir o teste

Ambiente de referência Linux, Python 3.10, GNU ls, RTK 1.2.0 no PATH e [tiktoken](https://github.com/openai/tiktoken) 0.12.0. A primeira carga do vocabulário pode precisar da internet. Nenhuma chave de modelo é necessária.

```bash
rtk --version
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r laboratorio/requirements.txt
python -m unittest -v
python -m laboratorio.medir --saida medicao-local
python -m laboratorio.cobertura
```

`laboratorio/medir.py` cria e remove uma pasta temporária, gera 75 arquivos `amostra-000.md` a `amostra-074.md` com seis bytes cada e registra as respostas em uma pasta nova. Para mudar a amostra, use `--arquivos 51 --saida medicao-local-51`. Ative `--web-digest` somente se tiver a ferramenta local compatível. Sem essa opção a busca literal funciona com a biblioteca padrão.

As contagens são feitas com `o200k_base` sobre o texto depois de substituir o dono, o grupo e a referência local de recuperação por marcadores. O [resumo salvo](../resultados/rtk.txt) contém `<ID>` no lugar da referência. Para testar `rtk recall` manualmente, use o identificador da sua própria execução. A recuperação depende do cache local. O script soma os tokens das duas respostas separadas. A versão, hora, sistema de arquivos e configuração podem alterar os valores.

O teste compara nomes sintéticos com um conjunto conhecido e registra os ausentes, extras e repetidos. A expressão usada pelo medidor cobre apenas o padrão de nomes do gerador. Para diretórios arbitrários, use a rota `nomes`.

**Preço.** `--preco-milhao 1` simula uma unidade monetária por milhão de tokens de entrada. Com essa tarifa hipotética, os textos de referência e de recuperação custariam 0,001844 e 0,000917 unidade. A medição não inclui instruções, chamadas, raciocínio, cache de prompt, resposta do modelo nem leitura da skill. Não foi medida a fatura de um agente ou o efeito causal da skill.

## Escolher a rota

```bash
python3 ferramentas/contexto.py triagem resultados
python3 ferramentas/contexto.py conferir resultados
python3 ferramentas/contexto.py nomes resultados
python3 ferramentas/contexto.py trechos README.md "metadados"
python3 ferramentas/contexto.py eventos < exemplos/estados.jsonl
```

- **Triagem** usa o RTK. A saída pode ser parcial.
- **Conferir** tenta recuperar o trecho omitido e compara os nomes com o diretório. Se o formato diferir da amostra ou a referência expirar, devolve os nomes locais em JSONL com aviso em stderr. A verificação detecta mudanças de nomes entre duas leituras, sem oferecer uma transação atômica. Nenhuma das rotas percorre subpastas.
- **Nomes** produz uma string JSON por entrada e inclui arquivos ocultos. Para nomes simples, `ls -1A` é uma alternativa menor.
- **Trechos** seleciona uma janela de duas linhas de cada lado de uma expressão literal, ignorando caixa. A opção `--web-digest` usa a sintaxe de busca do utilitário externo em um arquivo local. O recorte pode perder exceções distantes.
- **Eventos** preserva o último estado distinto por `id` na memória desta execução. Um sinal A, A, B, A gera A, B, A. O filtro compara as chaves em ordem estável e preserva a escrita dos decimais. Assim, `0.1` e `0.10` geram eventos separados. Use só em estados idempotentes. Contadores, transações e mensagens repetidas podem exigir todos os registros.

Em outro ensaio, um documento de 900 linhas de acompanhamento ocupou 7.207 tokens. A janela local usou 53 e a opção externa usou 77. Ambas encontraram o marcador sintético. O enunciado não exigia uma síntese completa.

## Compatibilidade com Codex

A integração anterior permanece disponível com `python3 ferramentas/adaptador.py --codex`. Quem encaminhava um evento `PreToolUse` diretamente à versão anterior precisa acrescentar essa opção. Nesse modo o programa consulta `rtk hook codex` e confere a resposta antes de propor o comando. Os [cinco casos originais](../resultados/propostas.json) usaram eventos sintéticos. Nenhum hook é instalado e o adaptador não altera permissões.

O cliente precisa enviar um evento completo. Um pedido com apenas `command` pertence à interface neutra. Se o hook não emitir sugestão, o modo Codex retorna `null`. Veja a montagem do evento sintético em [integracao.py](../tests/integracao.py). Um retorno vazio não autoriza nenhuma ação.

## Como conferir os dados do pacote

`python3 -m laboratorio.verificar` compara os arquivos de texto com as contagens de bytes, os nomes ausentes e repetidos, as porcentagens, os totais de sete tamanhos e os dados da página. Funciona offline com a biblioteca padrão. Para recalcular os tokens, use `python3 -m laboratorio.verificar --tokens` depois de instalar as dependências e obter o vocabulário.

Em novas medições, `laboratorio/medir.py` preserva o diagnóstico e termina com erro se o conjunto após a recuperação ficar incompleto ou apresentar duplicatas. `laboratorio/cobertura.py` também sinaliza a falha ao processo que o chamou. A triagem isolada pode ser parcial por definição.

## Como reproduzir a verificação do vídeo

O vídeo do repositório foi composto a 120 amostras por segundo. Cada quadro da edição de 60 fps combina duas amostras consecutivas com pesos iguais. Os três cortes caem entre pares. O master de produção fica separado do ZIP.

Com FFmpeg e FFprobe no PATH, execute [verificar_video.py](../laboratorio/verificar_video.py) na raiz do projeto.

```bash
python3 -m laboratorio.verificar_video
```

O [relatório desta edição](../resultados/video.json) registra as medições do vídeo do pacote. O verificador valida o formato e o instante de apresentação de cada quadro, decodifica o MP4 completo e conta pares de imagens consecutivas idênticas. Dois quadros com pixels diferentes podem parecer iguais. Um trecho de leitura com pouco movimento é esperado. A reprodução do feed depende do aparelho e do processamento do LinkedIn.

| Propriedade | Vídeo do pacote | Master de produção |
|---|---:|---:|
| Taxa constante | 60 fps | 120 fps |
| Quadros em 31 s | 1.860 | 3.720 |
| Intervalo entre quadros | 16,667 ms | 8,333 ms |
| Formato | H.264, 1080 × 1350 | H.264, 1080 × 1350 |

Para conferir uma cópia do master, use `python3 -m laboratorio.verificar_video CAMINHO_DO_MP4 --fps 120`. O vídeo para o feed segue o [limite de envio do LinkedIn](https://www.linkedin.com/help/lms/answer/a521719?lang=en-US).

## Alterações após a versão 2.3

- Novo comparativo do Harness, busca por vários termos obrigatórios com `--tambem` e formatação enxuta com `eventos --compacto`.

- A rota de eventos conserva decimais próximos, inclusive em estruturas aninhadas. A saída pode conter mais mudanças de estado do que em versões que arredondavam os valores.
- Os testes do [guia de integração](../docs/contratos.md) executam os exemplos de solicitação aceita, recusada e inválida.

## Versão 2.3

- O vídeo mostra o corte, a recuperação e a diferença de 927 tokens em 31 segundos. É silencioso, em H.264, 1080 × 1350 e 60 fps.
- Se o RTK falhar ou exceder o tempo na conferência, o programa avisa e usa JSONL. Uma mudança de nomes durante a leitura interrompe a conferência. O medidor mantém o diagnóstico de uma recuperação expirada.
- A suíte básica funciona sem instalar pacotes. O [fluxo para pull requests, envios à main e acionamento manual](../.github/workflows/testes.yml) prepara os testes em Linux e Windows, com Python 3.10 e 3.13. O ensaio com RTK instalado continua separado. Para rodá-lo, use `python3 -m tests.integracao` na raiz.
- A contagem de tokens representa os textos do terminal. Os ensaios posteriores registraram [oito sessões do piloto](agentes.md) e [36 sessões em duas rodadas](v2.md). Os agentes escolheram consultas predefinidas. O uso livre do terminal continua fora desses testes.
