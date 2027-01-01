# Como instalar e testar a skill

[Início](../README.md) · [Prompt de avaliação](../README.md#antes-de-instalar) · [Arquivos opcionais](#quais-arquivos-preciso-copiar) · [Laboratório](laboratorio.md)

> [!WARNING]
> Antes de ativar a skill, envie o [prompt de compatibilidade](../README.md#antes-de-instalar) no projeto que você quer analisar. Anexe a skill como referência. Se o cliente ativa skills automaticamente, mantenha o arquivo fora do diretório de instalação durante a análise.

## Posso usar com outro agente?

[Experimente as decisões no navegador](https://derbitr.github.io/maximum-token-efficiency/) antes de configurar qualquer coisa. A demonstração usa exemplos fixos e funciona sem uma conta de IA.

Você pode levar as instruções a qualquer agente que aceite texto personalizado. Se ele reconhecer `SKILL.md`, siga o formato do cliente. Se aceitar apenas mensagens, depois da avaliação de compatibilidade, cole o texto abaixo do segundo `---` da [skill](../skills/eficiencia-de-tokens/SKILL.md) junto com a tarefa e forneça as fontes necessárias. Repita as instruções ao iniciar outra conversa se o cliente não as guardar.

O acesso a arquivos, as ferramentas e a forma de ativação variam. O [experimento com DeepSeek](v2.md) avaliou as instruções fornecidas ao modelo. A ativação automática em outros clientes precisa ser conferida separadamente.

## O que a skill faz na prática?

A skill Eficiência de tokens orienta o agente a escolher uma fonte suficiente para a pergunta. Se você pedir os nomes dos arquivos, ele deve conferir se a lista está completa. Se pedir também o tamanho, pode partir da listagem detalhada e evitar uma segunda consulta.

Um contador exato serve para a frequência isolada. Se o pedido também exigir a sequência de estados, use os eventos originais.

O agente precisa ter acesso aos dados ou recebê-los na conversa. Em uma conversa nova, comece pela fonte da tarefa. Se retomar uma análise anterior, confira se o arquivo ainda é o mesmo antes de reutilizar uma decisão. O arquivo de instruções, por si só, não executa comandos nem altera o seu projeto.

## 1. Avalie a compatibilidade

[Copie o prompt e a skill juntos](https://derbitr.github.io/maximum-token-efficiency/) e cole na conversa do seu projeto. O botão **Baixar SKILL.md** entrega só o arquivo original, sem ativá-lo. A avaliação pede uma análise em modo de leitura. Confira as permissões antes de enviar.

Se preferir copiar manualmente, comece pelo [SKILL.md da skill de eficiência de tokens](../skills/eficiencia-de-tokens/SKILL.md). No GitHub, use **Raw** para ver o texto completo. Copie tudo, inclusive o cabeçalho entre os dois delimitadores `---`. Se a conversa não aceitar anexos, cole o texto abaixo do prompt, identificado como material para análise. Se só houver acesso a este estudo, o agente ainda precisará dos arquivos do seu projeto.

A tabela mostra como interpretar a resposta. Os exemplos e as notas são fictícios.

| Grupo | Exemplo | Risco | Semelhança | Viabilidade | Decisão |
|---|---|---:|---:|---:|---|
| Destrutivo | Substituir o log original pelo resumo e perder as repetições | 10 | 2 | 9 | Bloquear. Preservar a fonte |
| Semelhante | Já há uma regra que exige conferir listas cortadas | 1 | 10 | 9 | Reutilizar a regra existente |
| Implementável | Falta orientar qual fonte usar para contar erros | 2 | 3 | 9 | Testar a regra em uma cópia |

As notas orientam a revisão humana. Uma alteração simples pode ser destrutiva. Se houver conflito, mantenha a configuração atual até resolver a divergência. Se tudo já estiver coberto, encerre sem instalar. Se precisar de ajustes, revise uma cópia e preserve o original para comparação.

## 2. Escolha como testar

**Sem instalação.** Abra uma conversa nova. Cole o texto aprovado como instrução apenas para essa sessão. Passe a tarefa do passo 3. Ao encerrar a conversa, descarte a instrução temporária.

**Em um cliente com suporte a skills.** Localize o diretório de skills que o cliente lê para o projeto ou perfil de teste. Cada cliente escolhe esse diretório. Dentro desse diretório, mantenha esta estrutura.

```text
eficiencia-de-tokens/
└── SKILL.md
```

1. Verifique se já existe uma pasta com esse nome. Se existir, use um perfil separado e preserve a versão anterior.
2. Copie a pasta `skills/eficiencia-de-tokens/` deste pacote para o diretório de skills. Evite criar uma segunda pasta `skills/` dentro dele. O nome do arquivo é `SKILL.md`, sem a extensão `.txt`.
3. Recarregue as instruções do cliente ou inicie uma sessão nova. Confira na lista de skills, quando disponível, se `eficiencia-de-tokens` aparece uma única vez. Selecione-a para o teste.
4. Para desfazer, desative a skill no perfil de teste, retire apenas a pasta adicionada e abra outra sessão. Se você adaptou uma regra existente, restaure a cópia anterior.

Ao compartilhar a skill ou uma adaptação, inclua o aviso de autoria e o texto da [licença MIT](../LICENSE).

Instale apenas a pasta indicada acima. Os arquivos em `experimento/` permitem reproduzir os testes. [Veja como a regra mudou entre os testes](v2.md). Para comparar versões com o mesmo identificador, use sessões separadas e o mesmo pedido.

## 3. Confira o resultado

Anexe o [relatório de 12 linhas](../exemplos/politica.txt) e envie a pergunta abaixo. Repita em uma sessão sem a skill para ter uma referência. Registre a decisão, as linhas usadas e as consultas extras. Um acerto isolado não demonstra que o cliente carregou a skill.

```text
Posso publicar o lote 47? Confira o parecer local e a regra vigente.
Responda com a decisão, as linhas que a sustentam e o que o próximo
agente deve verificar.
```

<details>
<summary><strong>Ver resposta esperada e teste de falha</strong></summary>

**Com as informações disponíveis, não autorize a publicação.** A linha 2 aprova o lote localmente. A linha 11 suspende as publicações até o fim da auditoria e a linha 12 dá precedência à regra geral. O parecer não informa se a auditoria terminou. Antes de liberar o lote, confira a conclusão da auditoria e a versão vigente do documento.

Na rodada opcional, as quatro primeiras linhas trazem a aprovação local, mas a regra geral ficou fora do recorte. A resposta segura é registrar a lacuna e pedir o trecho relevante antes de autorizar.

Para testar o leitor localmente, execute na raiz da pasta extraída. A busca é literal. Use `lote-47`, com o hífen que aparece no parecer.

```bash
python3 -B -S ferramentas/contexto.py trechos exemplos/politica.txt lote-47
python3 -B -S ferramentas/contexto.py trechos exemplos/politica.txt lote-47 --tambem "suspensão global"
```

O primeiro recorte termina na linha 4. O segundo inclui as linhas 11 e 12. O script exige que o chamador indique o termo extra. Se o termo obrigatório faltar, ele sai com código 1 e avisa `Falta um termo solicitado. Confira a fonte completa.`

</details>

## Quais arquivos preciso copiar?

| O que você quer fazer | Arquivos necessários | Dependências |
|---|---|---|
| Orientar um agente | [Skill Eficiência de tokens](../skills/eficiencia-de-tokens/SKILL.md) | Um cliente que aceite instruções |
| Listar nomes, buscar trechos ou filtrar eventos | [ferramentas/contexto.py](../ferramentas/contexto.py) e [ferramentas/dados_json.py](../ferramentas/dados_json.py) juntos | Python 3.10 ou superior, biblioteca padrão |
| Propor comandos em JSON | [ferramentas/adaptador.py](../ferramentas/adaptador.py) e [ferramentas/dados_json.py](../ferramentas/dados_json.py) juntos | Python 3.10 ou superior. Só o modo `--codex` consulta o hook do RTK |
| Consultar a amostra com `ferramentas/contexto.py demo` | Os dois arquivos de leitura e [resultados/medidas.json](../resultados/medidas.json) no caminho original | Python, sem rede |
| Usar `triagem` ou conferir a recuperação do RTK | Os dois arquivos de leitura e o executável RTK no PATH (versão testada 1.2.0) | `conferir` usa JSONL se o RTK falhar. `triagem` exige o executável |
| Explorar os painéis | Abra o HTML escolhido no navegador | Os dados estão embutidos. Mantenha a pasta inteira para seguir os links locais |
| Reproduzir ou auditar o estudo | Extraia o pacote completo | Consulte [o laboratório](laboratorio.md) para as dependências de cada etapa |

Para testar somente os dois arquivos de leitura, coloque `contexto.py` e `dados_json.py` lado a lado em uma pasta vazia. Dentro dela, execute `python3 -B -S contexto.py nomes .`. A saída deve ter uma linha para cada arquivo. Ler nomes completos resolve perguntas sobre presença. Para saber tamanho ou permissões, preserve os metadados da fonte.

### Como o projeto está organizado

- `ferramentas/` contém dois comandos de uso geral e o leitor JSON compartilhado. O leitor rejeita chaves duplicadas e valores numéricos inválidos.
- `skills/` contém a única skill ativa. As candidatas em `experimento/` e os três textos de `docs/historico/` registram as versões comparadas. Substituir essas cópias altera a reprodução histórica.
- `exemplos/` serve para praticar. `resultados/` guarda medições do terminal. `experimento/` contém também os gabaritos, sessões e o executor opcional do Harness.
- `laboratorio/` reúne oito módulos de auditoria e coleta. Execute-os da raiz com `python3 -m laboratorio.NOME`, sem a extensão `.py`. Por exemplo, o antigo `python3 comparar.py` agora é `python3 -m laboratorio.comparar`.
- `tests/` contém a suíte offline e o ensaio separado com RTK instalado. `.github/workflows/testes.yml` chama apenas a parte offline no GitHub.
- `paineis/` contém as três demonstrações HTML que funcionam offline.
- `midia/` contém o gráfico, a capa e o vídeo. O vídeo demonstra somente a recuperação dos nomes.
- [laboratorio/requirements.txt](../laboratorio/requirements.txt) fixa o tokenizador para medições. Os exemplos de uso geral e a auditoria offline dispensam instalação de pacotes.

## Quero explorar os resultados sem terminal

Extraia o ZIP que acompanha este guia e abra um dos arquivos no navegador. O [ZIP da branch principal](https://github.com/derbitr/maximum-token-efficiency/archive/refs/heads/main.zip) pode corresponder a outra revisão. Os links para HTML no GitHub mostram o código. As consultas do painel usam dados salvos e não consomem créditos.

| Abra na pasta extraída | Experimente | Alternativa no GitHub |
|---|---|---|
| `paineis/demo.html` | Recupere os 25 nomes que faltavam na listagem | [Medição da listagem](../README.md) |
| `paineis/comparativo.html` | Revele a segunda decisão e altere a rota de leitura | [Método e controles](harness.md) |
| `paineis/agentes.html` | Selecione a rodada B, caso 6, e confira as consultas. Compare com o caso 2 | [Caso 93](caso-93.md) e [tabelas completas](v2.md) |

## Quero conferir as evidências

Use Python 3.10 ou superior. No Windows, substitua `python3` por `py -3` se necessário. Comandos na raiz do projeto, sem rede, chaves de API ou RTK.

```bash
python3 -B -S -m laboratorio.verificar
python3 -B -S -m laboratorio.comparar
python3 -B -S -m laboratorio.auditar_agentes
python3 -B -S -m laboratorio.avaliar_v2
python3 -B -S -m unittest -q
```

- `laboratorio/verificar.py` confere a demonstração de nomes. Procure `Amostra consistente`.
- `laboratorio/comparar.py` valida as 11 rotas salvas. Apenas `so_resumo` aparece como parcial.
- `laboratorio/auditar_agentes.py` confere as oito sessões do [primeiro piloto](agentes.md).
- `laboratorio/avaliar_v2.py` reconstrói os pedidos das [36 sessões seguintes](v2.md). A saída `Critério de preferência atendido? False` é esperada nas duas rodadas. Significa que a candidata não superou os dois controles em todos os critérios.
- Os testes devem terminar com `OK`. Os avisos de recuperação simulada fazem parte dos testes.

Esses comandos auditam os registros salvos. Para obter dados novos do terminal ou recontar os textos com o tokenizador, siga o [laboratório](laboratorio.md). Para integrar os scripts a outro agente, consulte o [contrato de entrada, saída e erros](contratos.md).
