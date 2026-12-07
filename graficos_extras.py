"""
Gráficos complementares da base heart.csv (os principais estão em analise.py).

Como executar, a partir da pasta principal do projeto:
    .venv\\Scripts\\python.exe graficos_extras.py

Saída: outputs/figuras, gráficos 07 a 12 (PNG, 300 dpi). Os dados não são alterados.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # grava os gráficos sem abrir janelas
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.proportion import proportion_confint

sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parent  # pasta principal do projeto
PASTA_GRAFICOS = RAIZ / "outputs" / "figuras"
SEMENTE = 42  # a mesma de analise.py

# Paleta Okabe-Ito, distinguível por daltônicos
AZUL, LARANJA = "#0072B2", "#D55E00"
TINTA, CINZA, GRADE = "#222222", "#666666", "#E3E3E3"
plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA,
    "ytick.color": TINTA, "axes.edgecolor": CINZA, "axes.spines.top": False,
    "axes.spines.right": False, "axes.axisbelow": True, "grid.color": GRADE,
})

NUMERICAS = {"Idade": ("Idade", "anos"),
             "Pressao_Repouso": ("Pressão em repouso", "mmHg"),
             "Colesterol": ("Colesterol", "mg/dL"),
             "FC_Maxima": ("FC máxima", "bpm"),
             "Depressao_ST": ("Depressão do ST", "valor registrado")}
CATEGORIAS = {
    "Sexo": ("Sexo", {0: "Feminino", 1: "Masculino"}),
    "Tipo_Dor_Peito": ("Tipo de dor no peito", {
        0: "Angina típica", 1: "Angina atípica", 2: "Dor não anginosa", 3: "Assintomático"}),
    "Glicemia_Jejum_Alta": ("Glicemia de jejum alta", {0: "Não", 1: "Sim"}),
    "ECG_Repouso": ("ECG em repouso", {
        0: "Normal", 1: "Anormalidade ST-T", 2: "Hipertrofia ventricular"}),
    "Angina_Exercicio": ("Angina no exercício", {0: "Não", 1: "Sim"}),
    "Inclinacao_ST": ("Inclinação do ST", {0: "Ascendente", 1: "Plana", 2: "Descendente"}),
    "Talassemia": ("Talassemia", {1: "Normal", 2: "Defeito fixo", 3: "Defeito reversível"}),
    "Vasos_Coloridos": ("Nº de vasos coloridos", {i: str(i) for i in range(4)}),
}

df = pd.read_csv(RAIZ / "dados" / "heart.csv")
y = df["Doenca_Cardiaca"]
sem, com = df[y == 0], df[y == 1]
N_SEM, N_COM = f"Sem doença (n = {len(sem)})", f"Com doença (n = {len(com)})"
rng = np.random.default_rng(SEMENTE)


def virgula(valor, casas=2):
    return f"{valor:.{casas}f}".replace(".", ",").replace("-", "−")


EIXO_VIRGULA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))


def salvar(fig, titulo, nome):
    fig.suptitle(titulo, fontsize=13, fontweight="bold")
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    fig.savefig(PASTA_GRAFICOS / nome, dpi=300, bbox_inches="tight",
                pad_inches=0.15, facecolor="white")
    plt.close(fig)


# 7. Violinos com todos os pacientes (alternativa aos boxplots)
fig, eixos = plt.subplots(2, 3, figsize=(12, 8.5), layout="constrained")
fig.get_layout_engine().set(w_pad=0.15, h_pad=0.15)
for ax, (var, (rotulo, unidade)) in zip(eixos.flat, NUMERICAS.items()):
    violinos = ax.violinplot([sem[var], com[var]], widths=0.8, showextrema=False)
    for i, (corpo, grupo, cor) in enumerate(
            zip(violinos["bodies"], (sem[var], com[var]), (AZUL, LARANJA)), start=1):
        corpo.set(facecolor=cor, alpha=0.25)
        # Deslocamento horizontal aleatório só para separar os pontos
        ax.scatter(i + rng.uniform(-0.13, 0.13, len(grupo)), grupo, s=10, color=cor,
                   alpha=0.6, linewidths=0)
        ax.hlines(grupo.median(), i - 0.25, i + 0.25, color=TINTA, linewidth=2.5)
    ax.set_xticks([1, 2], ["Sem doença", "Com doença"])
    ax.set_title(rotulo)
    ax.set_ylabel(unidade)
    ax.grid(axis="y")
eixos.flat[-1].axis("off")
eixos.flat[-1].legend(handles=[
    Patch(color=AZUL, label=N_SEM), Patch(color=LARANJA, label=N_COM),
    Line2D([], [], color=TINTA, linewidth=2.5, label="Mediana"),
    Line2D([], [], color=CINZA, marker="o", markersize=4, linestyle="", label="Um paciente")],
    title="Doença cardíaca", loc="center", frameon=False, fontsize=11, title_fontsize=11)
salvar(fig, "Distribuição das variáveis numéricas, com todos os pacientes",
       "07_violinos_numericas.png")

# 8. Barras empilhadas de 100% (alternativa às barras de %)
fig, ax = plt.subplots(figsize=(10, 11), layout="constrained")
pos, marcas, nomes = 0, [], []
for var, (rotulo, categorias) in CATEGORIAS.items():
    ax.text(0, pos, rotulo, fontweight="bold", va="center")
    pos += 1
    for codigo, nome in categorias.items():
        grupo = y[df[var] == codigo]
        pct = 100 * grupo.mean()
        ax.barh(pos, pct, height=0.75, color=LARANJA, edgecolor="white", linewidth=1.5)
        ax.barh(pos, 100 - pct, left=pct, height=0.75, color=AZUL, edgecolor="white",
                linewidth=1.5)
        for x, valor in ((pct / 2, pct), (pct + (100 - pct) / 2, 100 - pct)):
            ax.text(x, pos, f"{valor:.0f}%", color="white", ha="center", va="center",
                    fontweight="bold", fontsize=9)
        ax.text(101.5, pos, f"n = {len(grupo)}", va="center", fontsize=9)
        marcas.append(pos)
        nomes.append(nome)
        pos += 1
    pos += 0.3
ax.set_yticks(marcas, nomes)
ax.set_ylim(pos - 0.5, -0.7)
ax.set_xlim(0, 100)
ax.set_xlabel("Pacientes da categoria (%)")
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
fig.legend(handles=[Patch(color=LARANJA, label="Com doença"),
                    Patch(color=AZUL, label="Sem doença")],
           loc="outside lower center", ncols=2, frameon=False)
salvar(fig, "Pacientes com e sem doença cardíaca em cada categoria",
       "08_barras_empilhadas.png")

# 9. Mapa de calor: correlações de Spearman entre numéricas, vasos e doença
rotulos = {v: r for v, (r, _) in NUMERICAS.items()} | {
    "Vasos_Coloridos": "Nº de vasos", "Doenca_Cardiaca": "Doença cardíaca"}
corr = df[list(rotulos)].corr(method="spearman").to_numpy()
visivel = np.ma.masked_where(np.triu(np.ones_like(corr, dtype=bool)), corr)[1:, :-1]
mapa = LinearSegmentedColormap.from_list("azul_laranja", [AZUL, "#F2F2F2", LARANJA])
fig, ax = plt.subplots(figsize=(9, 7), layout="constrained")
imagem = ax.imshow(visivel, cmap=mapa, vmin=-0.6, vmax=0.6)
for (i, j), valor in np.ndenumerate(corr[1:, :-1]):
    if j <= i:
        ax.text(j, i, virgula(valor), ha="center", va="center",
                color="white" if abs(valor) > 0.45 else TINTA)
nomes = list(rotulos.values())
ax.set_xticks(range(6), nomes[:-1], rotation=35, ha="right", rotation_mode="anchor")
ax.set_yticks(range(6), nomes[1:])
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
barra = fig.colorbar(imagem, shrink=0.8, format=EIXO_VIRGULA)
barra.set_label("Correlação de Spearman (azul: negativa; laranja: positiva)")
barra.outline.set_visible(False)
salvar(fig, "Correlações entre as variáveis numéricas e a doença", "09_mapa_calor.png")

# 10. % com doença por faixa etária e sexo, com IC 95% de Wilson
faixas = pd.cut(df["Idade"], [0, 49, 59, 120], labels=["Até 49 anos", "50 a 59 anos",
                                                     "60 anos ou mais"])
fig, ax = plt.subplots(figsize=(9, 6), layout="constrained")
for k, (codigo, nome, cor, marca) in enumerate(
        ((0, "Feminino", AZUL, "o"), (1, "Masculino", LARANJA, "s"))):
    for i, faixa in enumerate(faixas.cat.categories):
        grupo = y[(df["Sexo"] == codigo) & (faixas == faixa)]
        inf, sup = proportion_confint(grupo.sum(), len(grupo), method="wilson")
        x = i + (-0.17 if k == 0 else 0.17)
        ax.vlines(x, 100 * inf, 100 * sup, color=cor, linewidth=2)
        ax.plot(x, 100 * grupo.mean(), marca, color=cor, markersize=10,
                label=nome if i == 0 else None)
        ax.text(x + 0.05, 100 * grupo.mean(),
                f"{100 * grupo.mean():.0f}%\n({grupo.sum()} de {len(grupo)})",
                va="center", fontsize=9)
        print(f"{faixa}, {nome}: {grupo.sum()}/{len(grupo)} "
              f"(IC 95% {100 * inf:.1f} a {100 * sup:.1f})")
ax.set_xticks(range(3), faixas.cat.categories)
ax.set_xlim(-0.5, 2.6)
ax.set_ylim(0, 100)
ax.set_ylabel("Pacientes com doença cardíaca (%)")
ax.grid(axis="y")
fig.legend(title="Sexo (linhas verticais: IC 95%)", loc="outside lower center", ncols=2,
           frameon=False)
salvar(fig, "Doença cardíaca por faixa etária e sexo", "10_faixa_etaria_sexo.png")

# 11. Dispersão: idade e FC máxima
fig, ax = plt.subplots(figsize=(9, 6.5), layout="constrained")
for grupo, nome, cor, marca in ((sem, N_SEM, AZUL, "o"), (com, N_COM, LARANJA, "^")):
    ax.scatter(grupo["Idade"], grupo["FC_Maxima"], s=40, color=cor, marker=marca,
               alpha=0.75, edgecolors="white", linewidths=0.6, label=nome)
    # Reta de tendência (mínimos quadrados) dentro de cada grupo
    b, a = np.polyfit(grupo["Idade"], grupo["FC_Maxima"], 1)
    x = np.array([grupo["Idade"].min(), grupo["Idade"].max()])
    ax.plot(x, a + b * x, color=cor, linewidth=2,
            linestyle="-" if marca == "o" else "--", label=f"Tendência: {nome[:10].lower()}")
    print(f"{nome}: inclinação {b:.2f} bpm por ano")
ax.set_xlabel("Idade (anos)")
ax.set_ylabel("FC máxima (bpm)")
ax.grid()
fig.legend(loc="outside lower center", ncols=2, frameon=False)
salvar(fig, "Idade e frequência cardíaca máxima, com e sem doença",
       "11_dispersao_idade_fc.png")

# 12. Calibração: risco previsto na validação cruzada x doença observada
preditores = ["Idade", "Sexo", "Pressao_Repouso", "Colesterol", "FC_Maxima",
              "Angina_Exercicio", "Depressao_ST"]
modelo = make_pipeline(StandardScaler(), LogisticRegression(C=np.inf, max_iter=1000))
partes = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEMENTE)
prob = cross_val_predict(modelo, df[preditores].astype(float), y, cv=partes,
                         method="predict_proba")[:, 1]
quintos = pd.qcut(prob, 5, labels=False)
fig, ax = plt.subplots(figsize=(7, 7.6), layout="constrained")
ax.plot([0, 100], [0, 100], color=CINZA, linestyle="--", linewidth=1,
        label="Calibração perfeita")
for q in range(5):
    grupo = y[quintos == q]
    previsto = 100 * prob[quintos == q].mean()
    inf, sup = proportion_confint(grupo.sum(), len(grupo), method="wilson")
    ax.vlines(previsto, 100 * inf, 100 * sup, color=AZUL, linewidth=2)
    ax.plot(previsto, 100 * grupo.mean(), "o", color=AZUL, markersize=9,
            label="Um quinto dos pacientes (IC 95%)" if q == 0 else None)
    print(f"Quinto {q + 1}: n={len(grupo)}, previsto {previsto:.1f}%, "
          f"observado {100 * grupo.mean():.1f}% (IC {100 * inf:.1f} a {100 * sup:.1f})")
ax.set(xlim=(0, 100), ylim=(0, 100), aspect="equal",
       xlabel="Risco médio previsto pelo modelo (%)",
       ylabel="Pacientes com doença, observado (%)")
ax.grid()
fig.legend(loc="outside lower center", ncols=2, frameon=False)
salvar(fig, "Calibração do modelo (validação cruzada)", "12_calibracao.png")

print("Gráficos salvos em: outputs/figuras")
