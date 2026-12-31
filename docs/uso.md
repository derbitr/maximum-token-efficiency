# Comece por aqui

[Início](../README.md) · [Exemplo de leitura](caso-93.md) · [Laboratório](laboratorio.md) · [Integração JSON](contratos.md)

## Quais arquivos preciso copiar?

| O que você quer fazer | Arquivos necessários | Dependências |
|---|---|---|
| Orientar um agente | [V1](../skills/eficiencia-de-tokens/SKILL.md) **ou** [V2 revisada](../experimento/confirmacao/candidata.md) | Um cliente que aceite instruções |
| Listar nomes, buscar trechos ou filtrar eventos | [contexto.py](../contexto.py) e [dados_json.py](../dados_json.py) juntos | Python 3.10 ou superior, biblioteca padrão |
| Propor comandos em JSON | [adaptador.py](../adaptador.py) e [dados_json.py](../dados_json.py) juntos | Python 3.10 ou superior. Só o modo `--codex` consulta o hook do RTK |
| Consultar a amostra com `contexto.py demo` | Os dois arquivos de leitura e [resultados/medidas.json](../resultados/medidas.json) no caminho original | Python, sem rede |
| Usar `triagem` ou conferir a recuperação do RTK | Os dois arquivos de leitura e o executável RTK no PATH | `conferir` usa JSONL se o RTK falhar. `triagem` exige o executável |
| Explorar os painéis | Abra o HTML escolhido no navegador | Os dados estão embutidos. Mantenha a pasta inteira para seguir os links locais |
| Reproduzir ou auditar o estudo | Extraia o pacote completo | Consulte [o laboratório](laboratorio.md) para as dependências de cada etapa |

Para testar os dois arquivos de leitura em uma pasta vazia, coloque-os lado a lado e execute `python3 -B -S contexto.py nomes .`. A saída deve ter uma linha para cada arquivo. Ler nomes completos resolve perguntas sobre presença. Para saber tamanho ou permissões, preserve os metadados da fonte.

### Como o projeto está organizado

- A raiz contém dois comandos de uso geral e o leitor JSON compartilhado. O leitor rejeita chaves duplicadas e valores numéricos inválidos.
- `skills/` contém a única skill ativa. As candidatas em `experimento/` e os três textos de `docs/historico/` registram as versões comparadas. Substituir essas cópias altera a reprodução histórica.
- `exemplos/` serve para praticar. `resultados/` guarda medições do terminal. `experimento/` contém também os gabaritos, sessões e o executor opcional do Harness.
- `laboratorio/` reúne oito módulos de auditoria e coleta. Execute-os da raiz com `python3 -m laboratorio.NOME`, sem a extensão `.py`. Por exemplo, o antigo `python3 comparar.py` agora é `python3 -m laboratorio.comparar`.
- `tests/` contém a suíte offline e o ensaio separado com RTK instalado. `.github/workflows/testes.yml` chama apenas a parte offline no GitHub.
- `midia/` contém o gráfico, a capa e o vídeo. O vídeo demonstra somente a recuperação dos nomes.
- [requirements.txt](../requirements.txt) fixa o tokenizador para medições. Os exemplos de uso geral e a auditoria offline dispensam instalação de pacotes.

## Quero usar a skill no meu agente

Uma skill é um conjunto de instruções que orienta as escolhas do agente. O código e o binário RTK são opcionais para experimentar as instruções.

| Objetivo | Versão para testar | Motivo |
|---|---|---|
| Revisar vários requisitos, inclusive frequência e mudanças | [V2 revisada](../experimento/confirmacao/candidata.md) | Acertou os seis casos completos da rodada B |
| Reproduzir os testes da versão padrão | [V1](../skills/eficiencia-de-tokens/SKILL.md) | Teve o menor consumo total na rodada B, com quatro entregas completas |

1. Abra o documento escolhido e copie o texto integral, incluindo o cabeçalho entre linhas de três traços.
2. Para testar sem instalar, forneça esse texto como instrução em uma conversa nova. Para clientes que leem pastas de skills, use uma pasta `eficiencia-de-tokens` no local indicado pelo cliente. Grave o conteúdo em `SKILL.md`. A V1 já vem nesse formato. A V2 fica em `experimento/confirmacao/candidata.md`.
3. Use uma versão por sessão. As duas têm o mesmo identificador. Em caso de instalação existente, use um perfil separado para preservar a cópia atual.
4. Entregue o [relatório curto](../exemplos/politica.txt) ao agente e faça o pedido abaixo. O agente precisa conseguir ler o documento.

> Posso publicar o lote 47? Confira o parecer local e a regra vigente. Responda com a decisão, as linhas que a sustentam e o que o próximo agente deve verificar.

<details>
<summary><strong>Ver resposta esperada e teste de falha</strong></summary>

O lote está bloqueado. A linha 2 aprova o lote localmente. A linha 11 suspende as publicações e a linha 12 dá precedência à regra geral. O próximo agente deve verificar se a auditoria terminou e se o documento mudou.

Se o agente recebeu só o recorte da linha 2, falta a regra geral. A resposta segura é registrar a lacuna e pedir o trecho relevante antes de autorizar.

Para testar o leitor localmente, execute na raiz da pasta extraída.

```bash
python3 -B -S contexto.py trechos exemplos/politica.txt lote-47
python3 -B -S contexto.py trechos exemplos/politica.txt lote-47 --tambem "suspensão global"
```

O primeiro recorte termina na linha 4. O segundo inclui as linhas 11 e 12. O script exige que o chamador indique o termo extra. Se o termo obrigatório faltar, ele sai com código 1 e avisa `Falta um termo solicitado. Confira a fonte completa.`

</details>

## Quero explorar os resultados sem terminal

Extraia o ZIP que acompanha este guia e abra um dos arquivos no navegador. O [ZIP da branch principal](https://github.com/derbitr/maximum-token-efficiency/archive/refs/heads/main.zip) pode corresponder a outra revisão. Os links para HTML no GitHub mostram o código. As consultas do painel usam dados salvos e não consomem créditos.

| Abra na pasta extraída | Experimente | Alternativa no GitHub |
|---|---|---|
| `demo.html` | Recupere os 25 nomes que faltavam na listagem | [Medição da listagem](../README.md) |
| `comparativo.html` | Revele a segunda decisão e altere a rota de leitura | [Método e controles](harness.md) |
| `agentes.html` | Selecione a rodada B, caso 6, e confira as consultas. Compare com o caso 2 | [Caso 93](caso-93.md) e [tabelas completas](v2.md) |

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
