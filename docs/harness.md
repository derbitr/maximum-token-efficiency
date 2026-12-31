# Quando vale reduzir o contexto de um agente?

[Guia de uso](uso.md) · [Painel offline](uso.md#quero-explorar-os-resultados-sem-terminal) · [Guia de integração](contratos.md) · [Voltar ao projeto](../README.md)

> Para saber o que aconteceu quando o modelo pôde escolher as consultas, veja o [piloto com oito sessões](agentes.md) e as [36 sessões que compararam as versões](v2.md).

Imagine que um agente recebe uma tarefa de revisão. O lote 47 parece pronto. Antes de afirmar isso, ele precisa listar os arquivos, conferir a política de liberação e explicar o que aconteceu nos dois processos que acompanharam o lote.

Há três maneiras de errar com pouco texto. O resumo pode omitir um arquivo. O trecho selecionado pode mostrar a aprovação e esconder a suspensão. Um filtro de duplicatas pode apagar uma volta legítima à etapa de teste. Por isso este experimento primeiro confere as evidências e só então compara o tamanho das respostas.

## O que é o Harness puro neste ensaio

O Harness coordena o trabalho do agente. Quando o agente pede um comando, a ferramenta Bash executa a leitura e prepara um texto de retorno. É nessa etapa que a integração atua.

Aqui, **Harness puro** significa a ferramenta Bash do DeepSeek Harness sem os scripts deste projeto. Ela pode executar tanto uma leitura integral quanto comandos específicos. O teste fornece os comandos de cada rota para comparar resultados sob as mesmas condições. Nenhum modelo escolheu comandos durante a medição. A leitura integral é uma referência explícita, não um comportamento padrão atribuído ao Harness.

A integração combina três mecanismos. O [RTK original](https://github.com/rtk-ai/rtk) faz a triagem e permite recuperar linhas. O código local confere os nomes, seleciona trechos e filtra mudanças de estado. A skill [Eficiência de tokens](../experimento/autonomia/v1.md) orienta a escolha, a retomada e a parada. O binário externo continua separado. A integração pode inclusive dispensá-lo se a pergunta pedir só nomes.

## Três decisões, três causas de economia

| Pergunta | Leitura integral | Com integração | O que foi conferido |
|---|---:|---:|---|
| Quais arquivos chegaram? | 1.842 | 917 | Os 75 nomes sem ausências, extras ou duplicatas |
| O lote pode sair? | 7.205 | 103 | A aprovação da linha 47 e a suspensão da linha 871 |
| Como o estado mudou? | 1.560 | 120 | As 12 transições na ordem original, inclusive o retorno para teste |
| **Total de tokens de retorno** | **10.607** | **1.140** | **9.467 tokens a menos** |

O texto de retorno caiu **89,25%**. A maior diferença veio da leitura do documento. Localizar a regra e sua ressalva retirou **7.102 tokens**, cerca de 75% da redução observada. Esse crédito pertence à seleção de contexto. Na listagem, o diferencial foi recuperar o que o resumo cortou.

### 1. Um arquivo ausente do resumo ainda pode existir

O primeiro retorno do RTK contém 50 nomes e custa 617 tokens. A recuperação acrescenta 25 nomes por 300 tokens. O script `conferir` faz as duas leituras internamente e compara o resultado com o diretório. Para este ensaio, a ferramenta Bash entrega um único texto com o resumo e o complemento. O gerador ainda compara os nomes com uma lista independente de 75 itens conhecidos.

Se precisar apenas dos nomes simples, `ls -1A` produziu 450 tokens. Para nomes com quebras de linha, prefira `ferramentas/contexto.py nomes`, que retorna uma string JSON por entrada. Se a auditoria exigir dono, permissões ou horários, preserve esses campos. A comparação de nomes não certifica equivalência de metadados.

O vídeo usa a medição anterior de 1.844 tokens em `ls -la`. A captura deste ensaio produziu 1.842. O texto da listagem inclui campos variáveis. As duas capturas ficam separadas em [medidas.json](../resultados/medidas.json) e [comparacao.json](../resultados/comparacao.json).

### 2. A primeira ocorrência autorizava. A segunda suspendia.

No relatório de 900 linhas, o identificador `lote-47` aparece nas duas decisões. A busca local junta as janelas de dois vizinhos de cada lado. O agente recebe dez linhas numeradas, o suficiente para encontrar a suspensão. O resultado correto neste cenário é **manter o lote bloqueado**.

Agora experimente um caso mais difícil. No [segundo documento](../exemplos/politica.txt), a suspensão vale para todos os lotes e não repete o identificador. Na raiz do pacote, compare os comandos.

```bash
python3 ferramentas/contexto.py trechos exemplos/politica.txt lote-47
python3 ferramentas/contexto.py trechos exemplos/politica.txt lote-47 --tambem "suspensão global"
```

A primeira consulta encontra a aprovação e termina na linha 4. A segunda inclui a suspensão da linha 11. A opção `--tambem` pode ser repetida. Ela exige todos os termos, une janelas sobrepostas e interrompe a consulta se faltar um termo. Funciona na busca literal local. Se você desconhece as exceções possíveis, leia a seção de restrições ou a fonte inteira. Um recorte não prova a inexistência de outra regra.

### 3. Eventos iguais podem representar coisas diferentes

Dois processos repetem o mesmo estado dez vezes por fase. A sequência de cada processo é fila → teste → revisão → teste → revisão → bloqueado. As 120 mensagens representam 12 transições. A segunda passagem por teste é relevante, mesmo que aquele estado já tenha aparecido antes.

O filtro `eventos` compara cada objeto com o último estado do mesmo `id`. O modo `--compacto` remove espaços de formatação e mantém o conteúdo, inclusive decimais. Na amostra, a filtragem reduz 1.560 para 156 tokens. A compactação leva de 156 a 120. Para pagamentos, contadores ou mensagens cujo número de ocorrências importa, mantenha o fluxo original.

## Qual componente fez a diferença?

| Mudança acumulada | Retorno | Situação |
|---|---:|---|
| Três leituras integrais | 10.607 | Referência completa |
| Trocar apenas a listagem pelo resumo RTK | 9.382 | Reprovada, faltam 25 nomes |
| Recuperar diretamente com `rtk recall` | 9.682 | Completa, 75 nomes |
| Conferir com `ferramentas/contexto.py conferir` | 9.682 | Mesma saída, agora verificada contra a pasta |
| Selecionar as duas janelas da política | 2.580 | Completa |
| Preservar apenas mudanças por identificador | 1.176 | Completa |
| Compactar a formatação do JSON | 1.140 | Completa |

Em `rtk_direto`, o Harness roda `rtk ls -la lote` e `rtk recall` com o identificador devolvido. O documento e os eventos continuam integrais. As duas saídas da listagem são contadas separadamente. Em `recuperado`, uma chamada ao script reúne o resumo e o complemento e compara os nomes com a pasta. O teste exige os mesmos textos e verifica ambos contra o manifesto de 75 nomes. Se a pasta já estiver incompleta, apenas compará-la consigo mesma não detecta entregas ausentes.

Recuperar os nomes **aumentou** o texto em 300 tokens. Esse aumento foi necessário para atender ao pedido. Escolher o menor número antes de conferir a resposta premiaria uma falha.

## E quando alguém já usa bem o terminal?

| Rota | Tokens de retorno | Quando faz sentido |
|---|---:|---|
| Harness com `ls -1A`, `grep` e `uniq` | 1.334 | Dados simples com repetições consecutivas |
| Harness com `ls -1A`, `grep` e `awk` por coluna | 710 | Formato conhecido e estável |
| Integração com RTK e recuperação | 1.140 | Triagem com complemento e conferência dos nomes |
| Integração com inventário JSONL | 748 | Nomes delimitados sem ambiguidade |
| Integração com `ls -1A` | 673 | Nomes simples, sem passar pelo binário RTK |

A comparação com o controle nativo muda a conclusão. Com os comandos já ajustados, a rota de 710 tokens é menor que a de 1.140. A diferença entre elas inclui o formato da listagem. As rotas de 748 e 673 usam o recorte e o filtro do projeto sem invocar RTK.

**Contraprova de formato.** O exemplo em `awk` usa a última coluna como chave. Com `id` no fim, ele emite 12 linhas e 156 tokens. Ao trocar apenas a ordem dos campos, emite 60 linhas e 780 tokens. Nos dois casos ainda é possível reconstruir as 12 transições. O filtro por `id` permanece em 12 linhas e 120 tokens. Isso compara dois programas específicos. É possível construir outros filtros nativos mais robustos.

## Qual é o custo da orientação?

Uma skill é um conjunto de instruções que o agente pode ler. A [V1 usada neste ensaio](../experimento/autonomia/v1.md) reúne as decisões dos três guias anteriores em 396 tokens. As versões históricas abaixo estão arquivadas para recontagem. A [skill para instalação](../skills/eficiencia-de-tokens/SKILL.md) é a V2 revisada. A tabela e o painel preservam a V1 que foi medida na época.

| Cenário | Retorno | Comandos | Instruções simuladas | Total |
|---|---:|---:|---:|---:|
| Leitura integral | 10.607 | 11 | 0 | 10.618 |
| RTK direto na listagem e recuperação | 9.682 | 19 | 0 | 9.701 |
| Integração sem instruções | 1.140 | 35 | 0 | 1.175 |
| Integração com os três guias anteriores | 1.140 | 35 | 1.182 | 2.357 |
| Integração com a skill única | 1.140 | 35 | 396 | 1.571 |

O identificador local de `recall` foi substituído por `<ID>` no comando e no aviso antes da contagem. Os 19 tokens de comandos da rota direta incluem as quatro chamadas. Contamos o arquivo Markdown inteiro da skill, inclusive o cabeçalho. O ensaio com a skill única fica **85,20%** abaixo da leitura integral nesta simulação. Os scripts respondem pelo recorte. A economia de 786 tokens entre as duas últimas linhas vem da diferença de extensão dos textos. Esse cálculo mede o tamanho das instruções. A comparação entre os três guias históricos e a skill única não avaliou a qualidade das respostas.

### De onde vieram as três práticas

| Guia | Tokens se lido por inteiro | Para que serve |
|---|---:|---|
| [RTK e cobertura](historico/rtk-cobertura.md) | 515 | Distinguir triagem de inventário completo |
| [Economia e gestão de threads](historico/economia-de-tokens-e-gestao-de-threads.md) | 372 | Escolher evidência mínima, procurar exceções e registrar a retomada |
| [Foco e parada](historico/foco-estrito-e-anti-desvio.md) | 295 | Evitar repetir uma consulta que não trouxe evidência nova |

Se as três forem lidas integralmente uma vez, entram **1.182 tokens** na conta. Somando também o texto dos comandos externos enviados à ferramenta, a leitura integral fica em `10.607 + 11 = 10.618` e a integração em `1.140 + 35 + 1.182 = 2.357`. A diferença nessa simulação é **77,80%**. A carga efetiva depende do cliente. As instruções não foram injetadas em uma sessão de modelo.

O ponto de equilíbrio muda com a referência. Contra a rota com `uniq`, comandos e retornos somam 1.356 tokens por tarefa, contra 1.175 na integração antes das skills. A diferença é de 181 por tarefa. Seriam necessárias **sete tarefas iguais** para compensar uma leitura única de 1.182 tokens, supondo reaproveitamento sem novo custo. Se as instruções forem reenviadas a cada tarefa, essa conta deixa de valer. Contra a rota de 710 tokens, repetir a rota com RTK não paga o custo adicional nessa amostra.

No [painel](../paineis/comparativo.html), clique em **Comparar em 3 tarefas**. Comandos e retornos do controle com `uniq` somam 4.068. A integração com uma leitura da skill única soma 3.921, pois `3 × 1.175 + 396 = 3.921`. Volte a duas tarefas e os 34 tokens adicionais mostram o limite. Se a orientação for enviada a cada tarefa, o custo de 396 supera a diferença de 181 em cada uma.

Para reproduzir o cálculo antigo, selecione **Três guias anteriores** e ajuste para sete tarefas. O controle com `uniq` usa 9.492 tokens. A integração usa 9.407 se as instruções forem carregadas uma única vez e 16.499 se as três forem lidas a cada tarefa. Volte a seis tarefas para ver o ganho desaparecer. O simulador de repetições sempre soma os comandos. As caixas de seleção controlam apenas a comparação de uma tarefa.

Para estimar um preço hipotético, multiplique a diferença de tokens de entrada pela tarifa por milhão e divida por um milhão. Não use essa estimativa como valor de fatura. Ficam de fora protocolo de ferramentas, mensagens anteriores, cache, raciocínio, novas tentativas e respostas do agente.

## Como conferir

Na raiz do pacote, com Python 3.10 ou superior, rode as duas verificações offline.

```bash
python3 -B -S -m laboratorio.comparar
python3 -B -S -m unittest tests.test_comparar -v
```

A primeira lê os [retornos normalizados](../resultados/retornos.json), confere a evidência das rotas e mostra as contagens salvas. A segunda exercita as falhas. Com `tiktoken==0.12.0` e o vocabulário `o200k_base` disponível, `python3 -m laboratorio.comparar --recontar` recalcula os tokens, inclusive os da V1 histórica e dos três guias históricos.

### O que faz uma coleta ser recusada

- A lista de 75 nomes precisa corresponder ao manifesto. A triagem precisa mostrar 50 e a recuperação deve começar com as mesmas linhas e completar as outras 25.
- A regra e a ressalva precisam aparecer nas janelas esperadas, com conteúdo e números de linha iguais aos da fonte. Acrescentar uma linha que inverte a decisão invalida o teste.
- Nos filtros por processo, as 12 mudanças precisam produzir exatamente 12 registros. Duplicar o último registro preserva o caminho, mas muda o custo da rota e invalida a comparação.
- A contraprova inverte a ordem dos campos nos 120 eventos. Reapresentar o fluxo original como se fosse invertido é um erro, mesmo que as transições sejam iguais.
- Os custos devem ser inteiros positivos. A mesma leitura usada em duas rotas precisa ter a mesma contagem. Para recalcular os valores a partir do texto, use `--recontar`.

Esses critérios pertencem à amostra deste repositório. Uma versão do RTK que mude o formato ou o ponto de corte pode exigir uma nova linha de base. Na rota de uso comum, `ferramentas/contexto.py conferir` usa JSONL se os avisos de corte divergirem do número de linhas recuperadas.

### Repetir a coleta com o Harness instalado

Ambiente utilizado em Linux com DSH `0.2.2-rc.1` instalado pelo pacote npm `@deepseek-ai/dsh`, Node `24.22.3`, RTK `1.2.0`, Python, tiktoken e os utilitários `ls`, `cat`, `grep`, `uniq` e `awk` no PATH. A primeira obtenção do vocabulário pode exigir rede. O pacote local do DSH precisa expor os módulos usados pelo [executor do ensaio](../experimento/dsh.mjs). Uma distribuição diferente pode exigir adaptação.

```bash
python3 -m laboratorio.comparar --coletar > nova-coleta.json
```

O [gerador](../laboratorio/comparar.py) cria uma pasta temporária, gera as entradas e copia os dois scripts de leitura de `ferramentas/` para a raiz temporária. Por isso, os comandos gravados no ensaio usam `contexto.py` sem o prefixo da pasta. O executor instancia `dsh-tool-bash`, `dsh-bash-local` e `dsh-subprocess-local` com comandos fixos, sem sessão, credenciais de modelo ou instalação de hooks. Cada chamada produz um texto renderizado pela ferramenta. Os comandos repetidos entre rotas são medidos uma vez e reutilizados na comparação. O teste interrompe a coleta diante de saída truncada, erro de execução ou evidência inesperada.

O dono, o grupo e a referência de recuperação recebem marcadores antes da contagem. A coleta usa `LC_ALL=C`. Datas, horários e metadados da listagem permanecem no texto e podem variar entre execuções. Para conferir os números originais, use `--recontar` sobre o registro salvo. Cada retorno é contado separadamente. Os comandos internos do script de conferência rodam localmente. O modelo só receberia o texto final daquela chamada.

## Como a escolha da fonte muda a resposta

No [piloto com oito sessões](agentes.md) e nas [36 sessões com as duas candidatas](v2.md), o agente escolheu quais dados consultar em um conjunto fechado de opções. Em cada caso, entreguei a mesma pergunta às condições comparadas. Registrei as leituras, as tentativas e a resposta final. No [lote 93](caso-93.md), só uma versão escolheu o log necessário para contar repetições.

Os ensaios usam unidades diferentes. Aqui cada linha mede texto de ferramenta ou uma simulação de instruções. Nas sessões, o total inclui a entrada e a saída informadas pelo modelo. Os percentuais das duas etapas não se somam. Ainda falta medir o comportamento com acesso livre ao terminal e comparar os valores estimados com uma cobrança real.
