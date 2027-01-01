# Um agente que escolhe o que ler também economiza tokens?

[Guia de uso](uso.md) · [Início](../README.md) · [Experimento com comandos fixos](harness.md) · [Skill inicial usada no piloto](../experimento/autonomia/v1.md)

No caso 2, o agente com a skill pediu a lista de nomes, o parecer sobre o lote, as regras gerais e as mudanças de estado. Já tinha todos os dados do gabarito. Em seguida, pediu uma segunda listagem, o relatório completo e o log inteiro. Cada nova chamada levou o histórico anterior junto. O agente sem a skill encerrou com a mesma resposta em duas chamadas.

**A skill reduziu o consumo em um dos quatro casos.** O total dos quatro aumentou 154,84%. As duas condições entregaram três respostas inteiramente corretas no formato exigido. A conta de 89,25% do [primeiro ensaio](harness.md) mede apenas a redução do texto de ferramentas escolhidas de antemão.

## O que mudou entre as sessões

Executei quatro pares no OpenDesign com `deepseek-v4.1-flash-1214`. Em cada par forneci a mesma tarefa e as mesmas dez opções de leitura. Em uma das sessões acrescentei a skill inteira à instrução de sistema. A condição sem skill começou nos casos 1 e 3. A condição com skill começou nos casos 2 e 4. Cada sessão começou sem a conversa anterior. O provedor registrou acertos de cache nas duas condições.

Os agentes escolheram consultas em JSON e decidiram quando entregar a resposta. O executor devolveu saídas previamente produzidas sobre arquivos sintéticos, incluindo saídas reais do RTK e dos scripts. Não houve terminal livre, leitura do ambiente pessoal nem escolha automática de carregar a skill. Cada sessão podia fazer até três rodadas de consultas e uma chamada final. O esforço solicitado foi `high`. O provedor confirmou o modelo e não retornou o esforço efetivo.

## Resultados por caso

| Caso | Sem skill | Com skill | Chamadas sem / com | O que aconteceu |
|---|---:|---:|---:|---|
| 1 · Lote 47 | 9.586 | 4.293 | 2 / 2 | Com a skill, o agente dispensou a leitura integral do relatório e do log. As duas respostas acertaram. |
| 2 · Lote 52 | 4.743 | 21.195 | 2 / 4 | O agente com a skill voltou às fontes completas. As duas respostas acertaram. |
| 3 · Lote 18 | 2.506 | 15.610 | 2 / 3 | O agente com a skill pediu o documento inteiro e o log. As duas respostas acertaram. |
| 4 · Lote 62 | 3.378 | 10.412 | 2 / 4 | Houve uma citação incompleta de um lado e uma falha de formato do outro. |
| **Soma em tokens** | **20.213** | **51.510** | **8 / 13** | **20 e 21 leituras, respectivamente** |

Uma leitura é a seleção de uma fonte. Uma chamada ao modelo pode pedir várias fontes. O tamanho dessas fontes e o número de turnos explicam por que a contagem de leituras sozinha diz pouco. Mesmo excluindo o quarto par, os três casos com acerto integral somaram 16.835 tokens sem a skill e 41.098 com ela.

### Por que houve empate no resultado estrito?

O [gabarito](../experimento/autonomia/gabarito.json) exige nomes ausentes e extras, decisão, as duas linhas de evidência e sequência de estados. A ordem dos nomes e citações é livre. Repetições indevidas e estados fora de ordem reprovam a resposta.

- **Decisão de liberar ou bloquear** · Ambos acertaram 4 de 4.
- **Conteúdo completo** · Sem a skill, o agente citou a regra geral da linha 299 no caso 4 e deixou de fora a aprovação local da linha 50. A regra bastava para bloquear o lote. O gabarito exigia as duas linhas. Resultado de 3 de 4 sem e 4 de 4 com a skill.
- **Conteúdo e formato** · Com a skill, o agente do caso 4 devolveu os valores certos fora da chave `final`, inclusive após o aviso de formato. O programa não aceitou a entrega. Resultado de 3 de 4 nos dois grupos. A leitura tolerante do conteúdo foi uma análise adicional, feita depois de observar a falha.

## O que custou cada condição

Somei os campos de uso das 21 respostas do OpenDesign, incluindo a tentativa de corrigir o formato. O cache já integra a entrada. A saída já inclui os tokens de raciocínio informados pelo provedor.

| Medida | Sem skill | Com skill |
|---|---:|---:|
| Entrada total | 16.152 | 45.511 |
| Parcela de entrada em cache | 1.792 | 24.320 |
| Entrada fora do cache | 14.360 | 21.191 |
| Saída | 4.061 | 5.999 |
| **Total de tokens** | **20.213** | **51.510** |
| **Estimativa em USD pela API Wallet** | **0,0018383904** | **0,0027404040** |

A primeira chamada de cada par usou 428 tokens de entrada sem skill e 908 com skill. A diferença observada foi de 480. Já os 396 tokens do arquivo no estudo anterior foram contados isoladamente com `o200k_base`. A comparação aqui usa os valores retornados pela API, incluindo a instrução de sistema a cada chamada.

Usei a [tarifa pública do modelo 1214](https://router.open-design.ai/models/deepseek-v4-1-flash-1214/) para uma simulação de pagamento por uso. Em dólares por milhão, apliquei 0,06 à entrada fora do cache, 0,0012 à parcela em cache e 0,24 à saída. A diferença estimada é **+49,07%**. A [documentação do OpenDesign](https://open-design.ai/help/faq/) distingue planos, créditos e carteira. O serviço devolveu os tokens sem o débito financeiro por chamada. O extrato da conta não foi conciliado.

## Como conferir sem gastar créditos

Na raiz do projeto, com Python 3.10 ou superior, execute os dois comandos.

```bash
python3 -B -S -m laboratorio.auditar_agentes
python3 -B -S -m unittest tests.test_agentes -v
```

O [auditor](../laboratorio/auditar_agentes.py) recompõe cada pedido, confere o hash do corpo enviado, a ordem dos pares, os totais de tokens e as respostas contra o gabarito. Use o [protocolo com as fontes](../experimento/autonomia/protocolo.json) e as [sessões sanitizadas](../experimento/autonomia/sessoes.json) para inspecionar as escolhas. Os arquivos registram contagens e respostas, sem credenciais, identificadores pessoais ou raciocínio privado. O auditor verifica a consistência local dos registros. Ele não autentica o extrato do serviço.

Houve uma tentativa por condição em cada cenário. Os casos foram preparados pelo autor e são variações da mesma família. A ordem de execução, o cache e a variação natural do modelo podem afetar o resultado. A continuação compara [duas revisões da skill em 36 sessões novas](v2.md).
