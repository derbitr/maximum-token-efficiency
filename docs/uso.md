# Comece por aqui

[Início](../README.md) · [Exemplo de leitura](caso-93.md) · [Laboratório](laboratorio.md) · [Integração JSON](contratos.md)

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

[Baixe o ZIP do projeto](https://github.com/derbitr/maximum-token-efficiency/archive/refs/heads/main.zip), extraia a pasta inteira e abra um dos arquivos no navegador. Os links para HTML no GitHub mostram o código. As consultas do painel usam dados salvos e não consomem créditos.

| Abra na pasta extraída | Experimente | Alternativa no GitHub |
|---|---|---|
| `demo.html` | Recupere os 25 nomes que faltavam na listagem | [Medição da listagem](../README.md) |
| `comparativo.html` | Revele a segunda decisão e altere a rota de leitura | [Método e controles](harness.md) |
| `agentes.html` | Selecione a rodada B, caso 6, e confira as consultas. Compare com o caso 2 | [Caso 93](caso-93.md) e [tabelas completas](v2.md) |

## Quero conferir as evidências

Use Python 3.10 ou superior. No Windows, substitua `python3` por `py -3` se necessário. Comandos na raiz do projeto, sem rede, chaves de API ou RTK.

```bash
python3 -B -S verificar.py
python3 -B -S comparar.py
python3 -B -S auditar_agentes.py
python3 -B -S avaliar_v2.py
python3 -B -S -m unittest -q
```

- `verificar.py` confere a demonstração de nomes. Procure `Amostra consistente`.
- `comparar.py` valida as 11 rotas salvas. Apenas `so_resumo` aparece como parcial.
- `auditar_agentes.py` confere as oito sessões do [primeiro piloto](agentes.md).
- `avaliar_v2.py` reconstrói os pedidos das [36 sessões seguintes](v2.md). A saída `Critério de preferência atendido? False` é esperada nas duas rodadas. Significa que a candidata não superou os dois controles em todos os critérios.
- Os testes devem terminar com `OK`. Os avisos de recuperação simulada fazem parte dos testes.

Esses comandos auditam os registros salvos. Para obter dados novos do terminal ou recontar os textos com o tokenizador, siga o [laboratório](laboratorio.md). Para integrar os scripts a outro agente, consulte o [contrato de entrada, saída e erros](contratos.md).
