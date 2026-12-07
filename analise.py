"""
Associação entre Doenca_Cardiaca (1 = presente, 0 = ausente) e as outras 13
variáveis da base heart.csv.

Como executar, a partir da pasta principal do projeto:
    .venv\\Scripts\\python.exe analise.py

Saídas: outputs/tabelas/tabelas.xlsx (uma tabela por aba) e outputs/figuras/*.png (300 dpi).
Ao final, executa também graficos_extras.py e tabelas_artigo.py.
Os dados não são alterados.
"""

import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # grava os gráficos sem abrir janelas
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, NullFormatter
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.outliers_influence import variance_inflation_factor

# Garante acentos corretos no terminal do Windows
sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent  # pasta principal do projeto
ARQ_DADOS = RAIZ / "dados" / "heart.csv"
ARQ_SAIDA = RAIZ / "outputs" / "tabelas" / "tabelas.xlsx"
PASTA_GRAFICOS = RAIZ / "outputs" / "figuras"

ALFA = 0.05
SEMENTE = 42
N_PERMUTACOES = 100_000
DESFECHO = "Doenca_Cardiaca"

NUMERICAS = ["Idade", "Pressao_Repouso", "Colesterol", "FC_Maxima", "Depressao_ST"]
CONTAGEM = "Vasos_Coloridos"

# Nomes das categorias, conforme dados/Dicionario_de_Variaveis.md
CATEGORIAS = {
    "Sexo": {0: "Feminino", 1: "Masculino"},
    "Tipo_Dor_Peito": {0: "Angina típica", 1: "Angina atípica",
                       2: "Dor não anginosa", 3: "Assintomático"},
    "Glicemia_Jejum_Alta": {0: "Não (≤ 120 mg/dL)", 1: "Sim (> 120 mg/dL)"},
    "ECG_Repouso": {0: "Normal", 1: "Anormalidade ST-T",
                    2: "Hipertrofia ventricular"},
    "Angina_Exercicio": {0: "Não", 1: "Sim"},
    "Inclinacao_ST": {0: "Ascendente", 1: "Plana", 2: "Descendente"},
    "Talassemia": {1: "Normal", 2: "Defeito fixo", 3: "Defeito reversível"},
}

# Preditores da regressão: (divisor, descrição da comparação do odds ratio)
PREDITORES = {
    "Idade": (10, "por +10 anos"),
    "Sexo": (1, "Masculino vs. Feminino"),
    "Pressao_Repouso": (10, "por +10 mmHg"),
    "Colesterol": (10, "por +10 mg/dL"),
    "FC_Maxima": (10, "por +10 bpm"),
    "Angina_Exercicio": (1, "Sim vs. Não"),
    "Depressao_ST": (1, "por +1 unidade"),
}

# ---------------------------------------------------------------------------
# Leitura e conferência dos dados
# ---------------------------------------------------------------------------
df = pd.read_csv(ARQ_DADOS)
if df.shape != (302, 14) or df.isna().any().any() or df[DESFECHO].sum() != 138:
    raise SystemExit("Os dados divergem do esperado (302 x 14, 138 com doença).")

y = df[DESFECHO]
com, sem = df[y == 1], df[y == 0]
COL_COM, COL_SEM = f"Com doença (n={len(com)})", f"Sem doença (n={len(sem)})"

resumo = []  # um teste principal por variável (13 no total)


def registrar(variavel, teste, p, medida, efeito):
    """Guarda o teste principal da variável para a correção de p."""
    resumo.append({"Variável": variavel, "Teste": teste,
                   "Medida de efeito": medida, "Efeito": efeito, "p original": p})


# ---------------------------------------------------------------------------
# 1. Variáveis numéricas
# ---------------------------------------------------------------------------
linhas = []
for var in NUMERICAS:
    linha = {"Variável": var}
    for nome, grupo in ((COL_COM, com[var]), (COL_SEM, sem[var])):
        linha[f"{nome}: média"] = grupo.mean()
        linha[f"{nome}: DP"] = grupo.std(ddof=1)
        linha[f"{nome}: mediana"] = grupo.median()
        linha[f"{nome}: Q1"] = grupo.quantile(0.25)
        linha[f"{nome}: Q3"] = grupo.quantile(0.75)
    u, p = stats.mannwhitneyu(com[var], sem[var], alternative="two-sided",
                              method="asymptotic")
    # A ponto-bisserial é a correlação de Pearson com variável 0/1;
    # o IC 95% usa a transformação z de Fisher.
    r = stats.pearsonr(y, df[var])
    ic = r.confidence_interval(1 - ALFA)
    linha |= {"U de Mann-Whitney": u, "p (Mann-Whitney)": p,
              "r ponto-bisserial": r.statistic,
              "IC 95% inf.": ic.low, "IC 95% sup.": ic.high}
    linhas.append(linha)
    registrar(var, "Mann-Whitney", p, "r ponto-bisserial", r.statistic)
tab_numericas = pd.DataFrame(linhas)


# ---------------------------------------------------------------------------
# 2 e 3. Funções para tabelas de n e %
# ---------------------------------------------------------------------------
def tabela_n_pct(var, rotulos):
    """n e % dentro de cada grupo, e % com doença dentro de cada categoria."""
    saida = []
    for codigo, rotulo in rotulos.items():
        a, b = int((com[var] == codigo).sum()), int((sem[var] == codigo).sum())
        saida.append({"Variável": var, "Categoria": rotulo,
                      f"{COL_COM}: n": a, f"{COL_COM}: %": 100 * a / len(com),
                      f"{COL_SEM}: n": b, f"{COL_SEM}: %": 100 * b / len(sem),
                      "% com doença na categoria": 100 * a / (a + b)})
    return pd.DataFrame(saida)


def p_permutacao(codigos, desfecho, esperado, qui2_obs):
    """Qui-quadrado por permutação: embaralha o desfecho com semente fixa."""
    rng = np.random.default_rng(SEMENTE)
    grupos = pd.factorize(codigos, sort=True)[0]
    desfecho = desfecho.to_numpy().copy()
    total = np.bincount(grupos)
    extremos = 0
    for _ in range(N_PERMUTACOES):
        rng.shuffle(desfecho)
        doentes = np.bincount(grupos, weights=desfecho)
        obs = np.column_stack([total - doentes, doentes])
        # Tolerância evita perder empates por arredondamento
        extremos += ((obs - esperado) ** 2 / esperado).sum() >= qui2_obs - 1e-9
    return (extremos + 1) / (N_PERMUTACOES + 1)


# ---------------------------------------------------------------------------
# 2. Vasos_Coloridos (contagem de 0 a 3)
# ---------------------------------------------------------------------------
tab_vasos = tabela_n_pct(CONTAGEM, {i: i for i in range(4)}).rename(
    columns={"Categoria": "Nº de vasos"})
u, p_mw = stats.mannwhitneyu(com[CONTAGEM], sem[CONTAGEM],
                             alternative="two-sided", method="asymptotic")
rho, p_rho = stats.spearmanr(df[CONTAGEM], y)
tab_vasos_testes = pd.DataFrame([
    {"Variável": CONTAGEM, "Teste": "Mann-Whitney", "Estatística": "U", "Valor": u, "p": p_mw},
    {"Variável": CONTAGEM, "Teste": "Correlação de Spearman", "Estatística": "rho",
     "Valor": rho, "p": p_rho},
])
registrar(CONTAGEM, "Mann-Whitney", p_mw, "rho de Spearman", rho)

# ---------------------------------------------------------------------------
# 3. Variáveis categóricas
# ---------------------------------------------------------------------------
tab_categoricas = pd.concat(
    [tabela_n_pct(v, r) for v, r in CATEGORIAS.items()], ignore_index=True)

linhas = []
for var in CATEGORIAS:
    cruzada = pd.crosstab(df[var], y)
    # Qui-quadrado de Pearson, sem correção de continuidade de Yates
    qui2, p_qui2, gl, esperado = stats.chi2_contingency(cruzada, correction=False)
    v_cramer = np.sqrt(qui2 / (len(df) * (min(cruzada.shape) - 1)))
    if esperado.min() >= 5:
        teste, p = "Qui-quadrado", p_qui2
    elif cruzada.shape == (2, 2):
        teste, p = "Exato de Fisher", stats.fisher_exact(cruzada)[1]
    else:
        teste = "Qui-quadrado por permutação"
        p = p_permutacao(df[var], y, esperado, qui2)
    linhas.append({"Variável": var, "Menor freq. esperada": esperado.min(),
                   "Qui-quadrado": qui2, "gl": gl, "Teste usado": teste,
                   "p": p, "V de Cramér": v_cramer})
    registrar(var, teste, p, "V de Cramér", v_cramer)
tab_cat_testes = pd.DataFrame(linhas)

# ---------------------------------------------------------------------------
# 4. Correção de Benjamini-Hochberg para os 13 valores de p
# ---------------------------------------------------------------------------
tab_resumo = pd.DataFrame(resumo)
assert len(tab_resumo) == 13
tab_resumo["p corrigido (BH)"] = multipletests(
    tab_resumo["p original"], alpha=ALFA, method="fdr_bh")[1]
tab_resumo["Significativo (5%)"] = np.where(
    tab_resumo["p corrigido (BH)"] < ALFA, "Sim", "Não")
tab_resumo = tab_resumo.sort_values("p original", ignore_index=True)

# ---------------------------------------------------------------------------
# 5. Regressão logística múltipla
# ---------------------------------------------------------------------------
X = df[list(PREDITORES)].astype(float)
for var, (divisor, _) in PREDITORES.items():
    X[var] /= divisor  # odds ratio por aumento de 10 unidades, quando indicado
Xc = sm.add_constant(X)
modelo = sm.Logit(y, Xc).fit(disp=False)
if not modelo.mle_retvals["converged"]:
    raise SystemExit("A regressão logística não convergiu.")
ic = modelo.conf_int(ALFA)

tab_logistica = pd.DataFrame([{
    "Variável": var, "Comparação": comparacao,
    "OR ajustado": np.exp(modelo.params[var]),
    "IC 95% inf.": np.exp(ic.loc[var, 0]), "IC 95% sup.": np.exp(ic.loc[var, 1]),
    "p": modelo.pvalues[var],
    "VIF": variance_inflation_factor(Xc.to_numpy(), Xc.columns.get_loc(var)),
} for var, (_, comparacao) in PREDITORES.items()])

# AUC em validação cruzada estratificada de 10 partes. C=inf: sem penalização,
# ou seja, o mesmo modelo ajustado acima. A padronização só ajuda a convergência.
classificador = make_pipeline(StandardScaler(),
                              LogisticRegression(C=np.inf, max_iter=1000))
partes = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEMENTE)
aucs = cross_val_score(classificador, X, y, cv=partes, scoring="roc_auc")
prob_cv = cross_val_predict(classificador, X, y, cv=partes, method="predict_proba")[:, 1]
auc_reunida = roc_auc_score(y, prob_cv)
tab_desempenho = pd.DataFrame([
    ("AUC média, validação cruzada (10 partes)", aucs.mean()),
    ("Desvio-padrão da AUC entre as partes", aucs.std(ddof=1)),
    ("Menor AUC entre as partes", aucs.min()),
    ("Maior AUC entre as partes", aucs.max()),
    ("AUC das previsões reunidas da validação cruzada (curva ROC)", auc_reunida),
    ("AUC nos próprios dados (sem validação)", roc_auc_score(y, modelo.predict(Xc))),
    ("Pseudo-R² de McFadden", modelo.prsquared),
    ("Pacientes", len(df)),
    ("Eventos (com doença)", int(y.sum())),
], columns=["Medida", "Valor"])

tab_notas = pd.DataFrame({"Notas": [
    "Porcentagens dos grupos: calculadas dentro de cada grupo (com e sem doença).",
    "IC 95% da correlação ponto-bisserial: transformação z de Fisher.",
    "Qui-quadrado de Pearson sem correção de Yates.",
    f"Qui-quadrado por permutação: {N_PERMUTACOES} permutações, semente {SEMENTE}.",
    "V de Cramér não tem sinal: mede a força, não a direção da associação.",
    "Correção de Benjamini-Hochberg: 13 testes principais, um por variável.",
    "Os valores de p da regressão logística não foram corrigidos.",
]})

# ---------------------------------------------------------------------------
# Gravação do Excel (uma tabela por aba)
# ---------------------------------------------------------------------------
ABAS = {
    "Resumo_p_corrigido": tab_resumo,
    "Numericas": tab_numericas,
    "Vasos_n_pct": tab_vasos,
    "Vasos_testes": tab_vasos_testes,
    "Categoricas_n_pct": tab_categoricas,
    "Categoricas_testes": tab_cat_testes,
    "Regressao_logistica": tab_logistica,
    "Desempenho_modelo": tab_desempenho,
    "Notas": tab_notas,
}


def formato(coluna):
    """Formato numérico do Excel; o valor completo continua na célula."""
    if coluna == "p" or coluna.startswith("p "):
        return '[<0.001]"<0,001";0.000'
    if coluna.endswith("%") and "IC" not in coluna or coluna.startswith("%"):
        return "0.0"
    if coluna in ("Efeito", "r ponto-bisserial", "IC 95% inf.", "IC 95% sup.",
                  "V de Cramér", "OR ajustado", "Valor"):
        return "0.000"
    return "0.00"


ARQ_SAIDA.parent.mkdir(parents=True, exist_ok=True)
with pd.ExcelWriter(ARQ_SAIDA, engine="openpyxl") as escritor:
    for aba, tabela in ABAS.items():
        tabela.to_excel(escritor, sheet_name=aba, index=False)
        ws = escritor.sheets[aba]
        ws.freeze_panes = "A2"
        for i, coluna in enumerate(tabela.columns, start=1):
            cab = ws.cell(1, i)
            cab.font = Font(bold=True)
            cab.fill = PatternFill("solid", fgColor="D9E2F3")
            cab.alignment = Alignment(wrap_text=True, vertical="center")
            textos = [len(v) for v in tabela[coluna] if isinstance(v, str)]
            ws.column_dimensions[get_column_letter(i)].width = max([14, *textos]) + 2
            for lin in range(2, len(tabela) + 2):
                cel = ws.cell(lin, i)
                if isinstance(cel.value, float) and not cel.value.is_integer():
                    cel.number_format = formato(coluna)

# ---------------------------------------------------------------------------
# Gráficos (PNG, 300 dpi)
# ---------------------------------------------------------------------------
# Azul e laranja-avermelhado da paleta Okabe-Ito, distinguíveis por daltônicos
AZUL, LARANJA = "#0072B2", "#D55E00"
TINTA, CINZA, GRADE = "#222222", "#666666", "#E3E3E3"
# Fundo branco para a grade não cruzar os números
FUNDO = {"facecolor": "white", "edgecolor": "none", "pad": 1}

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA,
    "ytick.color": TINTA, "axes.edgecolor": CINZA, "axes.spines.top": False,
    "axes.spines.right": False, "axes.axisbelow": True, "grid.color": GRADE,
})

ROTULOS = {
    "Idade": "Idade", "Sexo": "Sexo", "Tipo_Dor_Peito": "Tipo de dor no peito",
    "Pressao_Repouso": "Pressão em repouso", "Colesterol": "Colesterol",
    "Glicemia_Jejum_Alta": "Glicemia de jejum alta", "ECG_Repouso": "ECG em repouso",
    "FC_Maxima": "FC máxima", "Angina_Exercicio": "Angina no exercício",
    "Depressao_ST": "Depressão do ST", "Inclinacao_ST": "Inclinação do ST",
    "Vasos_Coloridos": "Nº de vasos coloridos", "Talassemia": "Talassemia",
}
UNIDADES = {"Idade": "anos", "Pressao_Repouso": "mmHg", "Colesterol": "mg/dL",
            "FC_Maxima": "bpm", "Depressao_ST": "valor registrado"}


def virgula(valor, casas=2):
    """Número com vírgula decimal e sinal de menos tipográfico."""
    return f"{valor:.{casas}f}".replace(".", ",").replace("-", "−")


EIXO_VIRGULA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))


def salvar(fig, nome):
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    fig.savefig(PASTA_GRAFICOS / nome, dpi=300, bbox_inches="tight",
                pad_inches=0.15, facecolor="white")
    plt.close(fig)


# Gráfico 1: boxplots das variáveis numéricas
fig, eixos = plt.subplots(2, 3, figsize=(12, 8.5), layout="constrained")
fig.get_layout_engine().set(w_pad=0.15, h_pad=0.15)
for ax, var in zip(eixos.flat, NUMERICAS):
    caixas = ax.boxplot([sem[var], com[var]], widths=0.5, patch_artist=True,
                        medianprops={"color": "white", "linewidth": 2},
                        whiskerprops={"color": CINZA}, capprops={"color": CINZA},
                        flierprops={"marker": "o", "markersize": 5, "alpha": 0.7,
                                    "markeredgecolor": "white"})
    for caixa, pontos, cor in zip(caixas["boxes"], caixas["fliers"], (AZUL, LARANJA)):
        caixa.set(facecolor=cor, edgecolor=cor)
        pontos.set_markerfacecolor(cor)
    ax.set_xticks([1, 2], ["Sem doença", "Com doença"])
    ax.set_title(ROTULOS[var])
    ax.set_ylabel(UNIDADES[var])
    ax.grid(axis="y")
# O sexto quadro traz a legenda
eixos.flat[-1].axis("off")
eixos.flat[-1].legend(
    handles=[Patch(color=AZUL, label=f"Sem doença (n = {len(sem)})"),
             Patch(color=LARANJA, label=f"Com doença (n = {len(com)})")],
    title="Doença cardíaca", loc="upper center", frameon=False, fontsize=11,
    title_fontsize=11)
eixos.flat[-1].text(0.5, 0.5, "Caixa: 1º ao 3º quartil\nLinha branca: mediana\n"
                    "Hastes: até 1,5 × intervalo interquartil\nPontos: valores extremos",
                    ha="center", va="center", color=CINZA, linespacing=1.6,
                    transform=eixos.flat[-1].transAxes)
fig.suptitle("Variáveis numéricas segundo a presença de doença cardíaca",
             fontsize=14, fontweight="bold")
salvar(fig, "01_boxplots_numericas.png")

# Gráfico 2: % com doença em cada categoria
tab_pct = pd.concat([tab_categoricas, tab_vasos.rename(
    columns={"Nº de vasos": "Categoria"})], ignore_index=True)
pct_geral = 100 * y.mean()
fig, eixos = plt.subplots(4, 2, figsize=(12, 12), layout="constrained", sharex=True)
fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
for ax, (var, t) in zip(eixos.flat, tab_pct.groupby("Variável", sort=False)):
    pct = t["% com doença na categoria"]
    n = t[f"{COL_COM}: n"] + t[f"{COL_SEM}: n"]
    ax.barh(range(len(t)), pct, height=0.6, color=LARANJA)
    ax.axvline(pct_geral, color=TINTA, linestyle="--", linewidth=1)
    for i, (valor, total) in enumerate(zip(pct, n)):
        # Rótulos em coluna à direita, fora da área das barras e da linha da média
        ax.text(1.03, i, f"{virgula(valor, 1)}% (n = {total})", va="center",
                fontsize=9, transform=ax.get_yaxis_transform())
    ax.set_yticks(range(len(t)), t["Categoria"].astype(str))
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20))
    ax.tick_params(axis="x", labelbottom=True)
    ax.set_title(ROTULOS[var], loc="left")
    ax.grid(axis="x")
for ax in eixos[-1]:
    ax.set_xlabel("Pacientes com doença cardíaca (%)")
fig.legend(handles=[Patch(color=LARANJA, label="% com doença na categoria (n = total da categoria)"),
                    Line2D([], [], color=TINTA, linestyle="--", linewidth=1,
                           label=f"Média geral: {virgula(pct_geral, 1)}%")],
           loc="outside lower center", ncols=2, frameon=False)
fig.suptitle("Percentual de pacientes com doença cardíaca por categoria",
             fontsize=14, fontweight="bold")
salvar(fig, "02_percentual_doenca_categorias.png")

# Gráfico 3: correlações ponto-bisserial e de Spearman, com sinal
corr = pd.concat([
    tab_numericas[["Variável", "r ponto-bisserial"]].set_axis(["var", "valor"], axis=1),
    pd.DataFrame({"var": [CONTAGEM], "valor": [rho]}),
], ignore_index=True).sort_values("valor")
fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
ax.barh(range(len(corr)), corr["valor"], height=0.6,
        color=np.where(corr["valor"] > 0, LARANJA, AZUL))
for i, valor in enumerate(corr["valor"]):
    ax.text(valor + np.sign(valor) * 0.012, i, ("+" if valor > 0 else "") + virgula(valor),
            va="center", ha="left" if valor > 0 else "right", bbox=FUNDO)
ax.axvline(0, color=TINTA, linewidth=1)
ax.set_yticks(range(len(corr)), [
    f"{ROTULOS[v]}\n({'Spearman' if v == CONTAGEM else 'ponto-bisserial'})"
    for v in corr["var"]])
ax.set_xlim(-0.6, 0.6)
ax.xaxis.set_major_formatter(EIXO_VIRGULA)
ax.set_xlabel("Coeficiente de correlação com doença cardíaca")
ax.grid(axis="x")
fig.legend(handles=[Patch(color=LARANJA, label="Positiva: valores maiores com doença"),
                    Patch(color=AZUL, label="Negativa: valores menores com doença")],
           loc="outside lower center", ncols=2, frameon=False)
fig.suptitle("Correlação das variáveis numéricas com doença cardíaca",
             fontsize=13, fontweight="bold")
salvar(fig, "03_correlacoes.png")

# Gráfico 4: V de Cramér (separado, pois não é comparável às correlações)
cramer = tab_cat_testes.sort_values("V de Cramér")
fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
ax.barh(range(len(cramer)), cramer["V de Cramér"], height=0.6, color=AZUL)
for i, valor in enumerate(cramer["V de Cramér"]):
    ax.text(valor + 0.008, i, virgula(valor), va="center", bbox=FUNDO)
ax.set_yticks(range(len(cramer)), [ROTULOS[v] for v in cramer["Variável"]])
ax.set_xlim(0, 0.6)
ax.xaxis.set_major_formatter(EIXO_VIRGULA)
ax.set_xlabel("V de Cramér (0 = sem associação; 1 = associação máxima)\n"
              "Mede a força, não a direção. Não comparar diretamente com as correlações.")
ax.grid(axis="x")
fig.suptitle("Força da associação das variáveis categóricas com doença cardíaca",
             fontsize=13, fontweight="bold")
salvar(fig, "04_v_de_cramer.png")

# Gráfico 5: forest plot dos odds ratios ajustados
forest = tab_logistica.sort_values("OR ajustado", ignore_index=True)
fig, ax = plt.subplots(figsize=(10.5, 5.5), layout="constrained")
for i, lin in forest.iterrows():
    inf, sup, odds = lin["IC 95% inf."], lin["IC 95% sup."], lin["OR ajustado"]
    signif = lin["p"] < ALFA
    cor = AZUL if signif else CINZA
    ax.plot([inf, sup], [i, i], color=cor, linewidth=2, solid_capstyle="butt")
    # Marcador cheio = significativo; vazado = não significativo
    ax.plot(odds, i, "s", markersize=8, color=cor, markeredgewidth=2,
            markerfacecolor=cor if signif else "white")
    ax.text(1.03, i, f"{virgula(odds)} ({virgula(inf)} a {virgula(sup)})",
            va="center", transform=ax.get_yaxis_transform())
ax.text(1.03, len(forest) - 0.35, "OR (IC 95%)", fontweight="bold",
        transform=ax.get_yaxis_transform())
ax.axvline(1, color=TINTA, linestyle="--", linewidth=1)
ax.set_xscale("log")
ax.set_xlim(0.5, 15)
ax.set_xticks([0.5, 1, 2, 5, 10])
ax.xaxis.set_major_formatter(EIXO_VIRGULA)
ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_ylim(-0.6, len(forest) - 0.1)
ax.set_yticks(range(len(forest)), [f"{ROTULOS[v]}\n({c})" for v, c in
                                   zip(forest["Variável"], forest["Comparação"])])
ax.set_xlabel("Odds ratio ajustado (escala logarítmica)\n"
              "Abaixo de 1: menor chance de doença. Acima de 1: maior chance.")
ax.grid(axis="x")
fig.legend(handles=[
    Line2D([], [], color=AZUL, marker="s", markersize=8, linewidth=2, label="p < 0,05"),
    Line2D([], [], color=CINZA, marker="s", markersize=8, linewidth=2,
           markerfacecolor="white", markeredgewidth=2, label="p ≥ 0,05"),
    Line2D([], [], color=TINTA, linestyle="--", linewidth=1, label="OR = 1 (sem associação)")],
    loc="outside lower center", ncols=3, frameon=False)
fig.suptitle("Odds ratios ajustados para doença cardíaca (regressão logística)",
             fontsize=13, fontweight="bold")
salvar(fig, "05_forest_plot_odds_ratios.png")

# Gráfico 6: curva ROC. Cada paciente é previsto pelo modelo que não o usou no
# ajuste; as previsões das 10 partes (as mesmas da AUC acima) são reunidas.
fpr, tpr, _ = roc_curve(y, prob_cv)
fig, ax = plt.subplots(figsize=(7, 7.2), layout="constrained")
ax.plot(fpr, tpr, color=AZUL, linewidth=2,
        label=f"Modelo, previsões reunidas (AUC = {virgula(auc_reunida, 3)})")
ax.plot([0, 1], [0, 1], color=CINZA, linestyle="--", linewidth=1,
        label="Acaso (AUC = 0,500)")
ax.set(xlim=(-0.01, 1.01), ylim=(-0.01, 1.01), aspect="equal",
       xlabel="1 − especificidade (falsos positivos)",
       ylabel="Sensibilidade (verdadeiros positivos)")
ax.xaxis.set_major_formatter(EIXO_VIRGULA)
ax.yaxis.set_major_formatter(EIXO_VIRGULA)
ax.grid()
ax.legend(loc="lower right", framealpha=1, edgecolor=GRADE,
          title=f"Média das 10 partes: AUC = {virgula(aucs.mean(), 3)} "
                f"(DP {virgula(aucs.std(ddof=1), 3)})")
fig.suptitle("Curva ROC com validação cruzada de 10 partes",
             fontsize=13, fontweight="bold")
salvar(fig, "06_curva_roc.png")

# ---------------------------------------------------------------------------
# Resultados no terminal
# ---------------------------------------------------------------------------
pd.set_option("display.width", 250, "display.max_columns", None)
for aba, tabela in ABAS.items():
    if aba != "Notas":
        print(f"\n=== {aba} ===")
        print(tabela.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
print(f"\nTabelas salvas em: {ARQ_SAIDA.relative_to(RAIZ).as_posix()}")
print(f"Gráficos salvos em: {PASTA_GRAFICOS.relative_to(RAIZ).as_posix()}")

# ---------------------------------------------------------------------------
# Gráficos complementares e tabelas em PNG
# ---------------------------------------------------------------------------
sys.stdout.flush()
for script in ("graficos_extras.py", "tabelas_artigo.py"):
    print(f"\nExecutando {script}", flush=True)
    subprocess.run([sys.executable, str(RAIZ / script)], check=True)
