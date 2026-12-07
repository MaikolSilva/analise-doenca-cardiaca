# Fatores associados à doença cardíaca: análise em Python

Análise estatística da base *Heart Disease* (Cleveland, UCI), com 302 pacientes: associação entre a presença de doença cardíaca e 13 características clínicas e de exames.

> **Aviso:** projeto de ensino e pesquisa. O modelo não foi validado para uso clínico e não deve ser usado para diagnóstico.

## Principais resultados

- A doença estava presente em 138 dos 302 pacientes (45,7%).
- Doze das 13 variáveis associaram-se à doença após a correção de Benjamini-Hochberg. A exceção foi a glicemia de jejum elevada (p = 0,641).
- O modelo de regressão logística, com 7 variáveis, teve AUC média de 0,855 na validação cruzada de 10 partes.

| Variável | OR ajustado | IC 95% |
|-|-|-|
| Sexo (masculino vs. feminino) | 5,67 | 2,75 a 11,67 |
| Angina induzida por exercício (sim vs. não) | 4,19 | 2,16 a 8,10 |
| Depressão do segmento ST (+1 unidade) | 1,84 | 1,38 a 2,47 |
| Idade (+10 anos) | 1,21 | 0,83 a 1,78 |
| Pressão arterial em repouso (+10 mmHg) | 1,14 | 0,95 a 1,36 |
| Colesterol (+10 mg/dL) | 1,06 | 1,00 a 1,13 |
| Frequência cardíaca máxima (+10 bpm) | 0,74 | 0,63 a 0,88 |

![Odds ratios ajustados, com intervalos de confiança de 95%](graficos/5_forest_plot_odds_ratios.png)

## Como executar

Requer Python 3.13 (versão testada: 3.13.7, no Windows 11). Abra o terminal na pasta do projeto.

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe analise_heart.py
.\.venv\Scripts\python.exe graficos_extras.py
.\.venv\Scripts\python.exe tabelas_artigo.py
```

**Linux ou macOS** (não testado)

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python analise_heart.py
.venv/bin/python graficos_extras.py
.venv/bin/python tabelas_artigo.py
```

Execute `analise_heart.py` primeiro: `tabelas_artigo.py` usa a planilha que ele gera. Feche `resultados/tabelas.xlsx` no Excel antes de rodar.

## Estrutura

| Caminho | Conteúdo |
|-|-|
| `heart.csv` | Dados usados na análise |
| `Dicionario_de_Variaveis.md` | Significado das variáveis e dos códigos |
| `analise_heart.py` | Testes, regressão, planilha e gráficos 1 a 6 |
| `graficos_extras.py` | Gráficos 7 a 12 |
| `tabelas_artigo.py` | Tabelas em PNG, em formato de artigo |
| `resultados/tabelas.xlsx` | Resultados, uma tabela por aba |
| `graficos/` | 12 gráficos (PNG, 300 dpi) |
| `tabelas_png/` | 6 tabelas (PNG, 600 dpi) |
| `docs/METODOLOGIA.md` | Métodos estatísticos e limitações |
| `docs/DADOS.md` | Origem, licença e observações sobre os dados |

## Bibliotecas

pandas, NumPy, SciPy, statsmodels, scikit-learn, Matplotlib e openpyxl. As versões exatas estão em `requirements.txt`.

## Licença e citação

- **Código:** licença MIT (veja `LICENSE`).
- **Dados:** CC BY 4.0, do UCI Machine Learning Repository. Ao usá-los, cite a fonte (veja `docs/DADOS.md`).
- **Para citar este projeto:** use os dados de `CITATION.cff`, ou o botão "Cite this repository" do GitHub.

## Uso de inteligência artificial

O código e a documentação foram desenvolvidos com o auxílio do Claude (Anthropic), por meio do Claude Code.
