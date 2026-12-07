# Metodologia das análises estatísticas

Estudo transversal com dados secundários. Desfecho: `Doenca_Cardiaca` (1 = presente, 0 = ausente). Nível de significância de 5%.

## Conferência dos dados

O `analise_heart.py` interrompe a execução se a base não tiver 302 linhas, 14 colunas, nenhum valor ausente e 138 pacientes com doença. Nenhum dado é alterado ou removido.

## Análise de cada variável

| Tipo | Variáveis | Descrição | Teste | Medida de associação |
|-|-|-|-|-|
| Numéricas | Idade, pressão em repouso, colesterol, FC máxima, depressão do ST | Média, desvio-padrão, mediana e quartis | Mann-Whitney | Correlação ponto-bisserial, IC 95% (z de Fisher) |
| Contagem | Vasos coloridos (0 a 3) | n e % | Mann-Whitney | Correlação de Spearman |
| Categóricas | Sexo, tipo de dor, glicemia, ECG, angina no exercício, inclinação do ST, talassemia | n e % | Qui-quadrado de Pearson, sem correção de Yates | V de Cramér |

Se houver frequência esperada menor que 5, o script usa o teste exato de Fisher em tabelas 2 × 2 e o qui-quadrado por permutação (100.000 permutações) nas maiores. Nesta base, só `ECG_Repouso` exigiu a permutação.

Os 13 valores de p, um por variável, são corrigidos pelo método de Benjamini-Hochberg.

## Regressão logística múltipla

- **Variáveis:** idade, sexo, pressão em repouso, colesterol, FC máxima, angina no exercício e depressão do ST, definidas antes da análise.
- **Estimativas:** odds ratio ajustado, IC 95%, p e fator de inflação da variância (VIF). Idade, pressão, colesterol e FC máxima são apresentados por aumento de 10 unidades. Os valores de p não são corrigidos.
- **Discriminação:** AUC em validação cruzada estratificada de 10 partes.
- **Calibração:** risco previsto e observado em quintos de risco, com IC 95% de Wilson.

## Reprodutibilidade

As permutações e a divisão da validação cruzada usam a semente 42.

## Limitações

- O desenho transversal não permite concluir causalidade.
- Os pacientes foram encaminhados para angiografia em um único centro, na década de 1980. Os resultados não valem diretamente para a população geral.
- O viés de seleção provavelmente explica a maior frequência de doença entre os assintomáticos.
- Algumas categorias são pequenas: "Anormalidade ST-T" tem 4 pacientes.
- A linearidade das variáveis numéricas no modelo não foi testada, e não houve validação externa.
- Veja também as observações sobre os dados em [DADOS.md](DADOS.md).
