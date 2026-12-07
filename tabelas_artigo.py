"""
Tabelas em PNG para artigo científico, no estilo de três linhas (sem linhas verticais).

Lê outputs/tabelas/tabelas.xlsx, portanto execute antes o analise.py:
    .venv\\Scripts\\python.exe analise.py
    .venv\\Scripts\\python.exe tabelas_artigo.py

Saída: outputs/tabelas/*.png, com 17 cm de largura e 600 dpi (inserir em 100%).
"""

import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent  # pasta principal do projeto
SAIDA = RAIZ / "outputs" / "tabelas"
LARGURA = 17 / 2.54  # 17 cm em polegadas
DPI = 600
CORPO, NOTA = 8.5, 7.5  # tamanhos de fonte em pontos
ALT_LINHA, ALT_NOTA = 0.19, 0.145  # alturas de linha em polegadas
MARGEM, RECUO, FOLGA = 0.04, 0.14, 0.10
plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "DejaVu Serif"]})

abas = pd.read_excel(SAIDA / "tabelas.xlsx", sheet_name=None)
COM, SEM = "Com doença (n=138)", "Sem doença (n=164)"
CAB_COM, CAB_SEM = "Com doença\n(n = 138)", "Sem doença\n(n = 164)"
ROTULOS = {
    "Idade": "Idade (anos)", "Pressao_Repouso": "Pressão arterial em repouso (mmHg)",
    "Colesterol": "Colesterol sérico (mg/dL)", "FC_Maxima": "FC máxima (bpm)",
    "Depressao_ST": "Depressão do segmento ST", "Sexo": "Sexo",
    "Tipo_Dor_Peito": "Tipo de dor no peito",
    "Glicemia_Jejum_Alta": "Glicemia de jejum > 120 mg/dL",
    "ECG_Repouso": "ECG em repouso", "Angina_Exercicio": "Angina induzida por exercício",
    "Inclinacao_ST": "Inclinação do segmento ST", "Talassemia": "Talassemia",
    "Vasos_Coloridos": "Número de vasos coloridos",
}
FONTE = ("Fonte: elaboração própria, com dados do Heart Disease Data Set "
         "(Cleveland), UCI Machine Learning Repository.")


# ---------------------------------------------------------------------------
# Formatação de números (vírgula decimal, arredondamento usual)
# ---------------------------------------------------------------------------
def num(v, casas=2):
    d = Decimal(repr(round(float(v), 10))).quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)
    return f"{d:f}".replace(".", ",").replace("-", "−")


def pval(p):
    return "< 0,001" if p < 0.001 else num(p, 3)


def n_pct(lin, grupo):
    return f"{lin[f'{grupo}: n']} ({num(lin[f'{grupo}: %'], 1)})"


# ---------------------------------------------------------------------------
# Desenho da tabela
# ---------------------------------------------------------------------------
TABELAS = []  # reaproveitadas por artigo_word.py


def tabela(arquivo, titulo, cabecalho, linhas, notas, grupos=()):
    """Primeira coluna à esquerda, demais centralizadas.

    linhas: listas de textos; primeira célula iniciada por tabulação é recuada.
    grupos: (texto, primeira coluna, última coluna) de um cabeçalho superior.
    """
    medidor = plt.figure(figsize=(1, 1), dpi=DPI)
    renderizador = medidor.canvas.get_renderer()

    def medir(texto, tam=CORPO, peso="normal"):
        t = medidor.text(0, 0, texto, fontsize=tam, fontweight=peso)
        larg = t.get_window_extent(renderizador).width / DPI
        t.remove()
        return larg

    def quebrar(texto, tam, peso="normal"):
        saida, atual = [], ""
        for palavra in texto.split():
            teste = f"{atual} {palavra}".strip()
            if medir(teste, tam, peso) > LARGURA - 2 * MARGEM:
                saida.append(atual)
                teste = palavra
            atual = teste
        return [*saida, atual]

    # Largura de cada coluna medida pelo conteúdo: impede sobreposição
    larguras = []
    for j, cab in enumerate(cabecalho):
        celulas = [medir(c, peso="bold") for c in cab.split("\n")]
        celulas += [medir(l[j].lstrip("\t")) + RECUO * l[j].startswith("\t")
                    for l in linhas if j < len(l) and l[j]]
        larguras.append(max(celulas) + FOLGA)
    sobra = LARGURA - 2 * MARGEM - sum(larguras)
    if sobra < 0:
        raise SystemExit(f"{arquivo}: conteúdo {-sobra:.2f} pol. mais largo que a página")
    larguras = [w + sobra / len(larguras) for w in larguras]
    inicio = [MARGEM + sum(larguras[:j]) for j in range(len(larguras) + 1)]

    TABELAS.append({"titulo": titulo, "cabecalho": cabecalho, "linhas": linhas,
                    "notas": notas, "grupos": grupos, "larguras": larguras})

    linhas_titulo = quebrar(titulo, CORPO + 1, "bold")
    linhas_nota = [q for nota in notas for q in quebrar(nota, NOTA)]
    plt.close(medidor)
    n_cab = max(c.count("\n") + 1 for c in cabecalho)
    alt_cab = 0.16 * n_cab + 0.1
    altura = (0.08 + 0.18 * len(linhas_titulo) + 0.06 + (0.24 if grupos else 0) + alt_cab
              + ALT_LINHA * len(linhas) + 0.14 + ALT_NOTA * len(linhas_nota) + 0.06)

    fig = plt.figure(figsize=(LARGURA, altura), facecolor="white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, LARGURA), ylim=(altura, 0))
    ax.axis("off")

    def regua(y, x0=MARGEM, x1=LARGURA - MARGEM, esp=0.6):
        ax.plot([x0, x1], [y, y], color="black", linewidth=esp, solid_capstyle="butt")

    y = 0.08
    for parte in linhas_titulo:
        ax.text(MARGEM, y + 0.09, parte, fontsize=CORPO + 1, fontweight="bold", va="center")
        y += 0.18
    y += 0.06
    regua(y, esp=1.2)
    if grupos:
        for texto, a, b in grupos:
            ax.text((inicio[a] + inicio[b + 1]) / 2, y + 0.12, texto, fontsize=CORPO,
                    fontweight="bold", ha="center", va="center")
            regua(y + 0.23, inicio[a] + 0.06, inicio[b + 1] - 0.06)
        y += 0.24
    for j, cab in enumerate(cabecalho):
        ax.text(inicio[0] if j == 0 else (inicio[j] + inicio[j + 1]) / 2, y + alt_cab / 2,
                cab, fontsize=CORPO, fontweight="bold",
                va="center" if chr(10) in cab else "center_baseline",
                ha="left" if j == 0 else "center", linespacing=1.15)
    y += alt_cab
    regua(y)
    y += 0.03
    for lin in linhas:
        for j, celula in enumerate(lin):
            recuo = RECUO if celula.startswith("\t") else 0
            ax.text(inicio[0] + recuo if j == 0 else (inicio[j] + inicio[j + 1]) / 2,
                    y + ALT_LINHA / 2, celula.lstrip("\t"), fontsize=CORPO,
                    va="center_baseline", ha="left" if j == 0 else "center")
        y += ALT_LINHA
    y += 0.03
    regua(y, esp=1.2)
    y += 0.06
    for parte in linhas_nota:
        ax.text(MARGEM, y + ALT_NOTA / 2, parte, fontsize=NOTA, va="center_baseline")
        y += ALT_NOTA
    SAIDA.mkdir(parents=True, exist_ok=True)
    fig.savefig(SAIDA / arquivo, dpi=DPI)
    plt.close(fig)
    print(f"{arquivo}: 17,0 x {num(altura * 2.54, 1)} cm")


# ---------------------------------------------------------------------------
# Tabela 1: variáveis numéricas
# ---------------------------------------------------------------------------
linhas = []
for _, l in abas["Numericas"].iterrows():
    casas = 2 if l["Variável"] == "Depressao_ST" else 1
    celulas = [ROTULOS[l["Variável"]].replace("Pressão arterial em repouso", "PA em repouso")
               .replace("Colesterol sérico", "Colesterol").replace("do segmento ST", "do ST")]
    for g in (COM, SEM):
        celulas += [f"{num(l[f'{g}: média'], casas)} ± {num(l[f'{g}: DP'], casas)}",
                    f"{num(l[f'{g}: mediana'], casas)} "
                    f"({num(l[f'{g}: Q1'], casas)}–{num(l[f'{g}: Q3'], casas)})"]
    linhas.append(celulas + [
        pval(l["p (Mann-Whitney)"]),
        f"{num(l['r ponto-bisserial'])} ({num(l['IC 95% inf.'])} a {num(l['IC 95% sup.'])})"])
tabela("tabela_1_variaveis_numericas.png",
       "Tabela 1. Variáveis numéricas segundo a presença de doença cardíaca (n = 302)",
       ["Variável", "Média ± DP", "Mediana\n(Q1–Q3)", "Média ± DP", "Mediana\n(Q1–Q3)",
        "p*", "r†\n(IC 95%)"], linhas,
       ["DP: desvio-padrão; Q1–Q3: primeiro e terceiro quartis; IC 95%: intervalo de confiança "
        "de 95%; PA: pressão arterial; FC: frequência cardíaca.",
        "* Teste de Mann-Whitney, sem correção para múltiplos testes (ver Tabela 4). "
        "† Correlação ponto-bisserial com doença cardíaca; IC pela transformação z de Fisher.",
        FONTE],
       grupos=[("Com doença (n = 138)", 1, 2), ("Sem doença (n = 164)", 3, 4)])

# ---------------------------------------------------------------------------
# Tabela 2: variáveis categóricas
# ---------------------------------------------------------------------------
linhas = []
for _, t in abas["Categoricas_testes"].iterrows():
    marca = "†" if "permutação" in t["Teste usado"] else ""
    linhas.append([ROTULOS[t["Variável"]], "", "", "",
                   f"{num(t['Qui-quadrado'])} ({t['gl']})", pval(t["p"]) + marca,
                   num(t["V de Cramér"])])
    cats = abas["Categoricas_n_pct"].query("Variável == @t['Variável']")
    for _, c in cats.iterrows():
        nome = c["Categoria"].split(" (")[0]
        linhas.append(["\t" + nome, n_pct(c, COM), n_pct(c, SEM),
                       num(c["% com doença na categoria"], 1), "", "", ""])
tabela("tabela_2_variaveis_categoricas.png",
       "Tabela 2. Variáveis categóricas segundo a presença de doença cardíaca (n = 302)",
       ["Variável", CAB_COM.replace("(n = 138)", "(n = 138), n (%)"),
        CAB_SEM.replace("(n = 164)", "(n = 164), n (%)"), "Doença na\ncategoria (%)",
        "χ² (gl)", "p*", "V de\nCramér"], linhas,
       ["Porcentagens entre parênteses calculadas dentro de cada grupo (coluna). "
        "gl: graus de liberdade; ECG: eletrocardiograma.",
        "* Qui-quadrado de Pearson, sem correção de Yates e sem correção para múltiplos testes "
        "(ver Tabela 4). † Qui-quadrado por permutação (100.000 permutações), devido a "
        "frequência esperada menor que 5.", FONTE])

# ---------------------------------------------------------------------------
# Tabela 3: número de vasos coloridos
# ---------------------------------------------------------------------------
mw, sp = (abas["Vasos_testes"].iloc[i] for i in (0, 1))
tabela("tabela_3_vasos_coloridos.png",
       "Tabela 3. Número de vasos principais coloridos por fluoroscopia segundo a presença "
       "de doença cardíaca (n = 302)",
       ["Número de vasos", CAB_COM.replace("(n = 138)", "(n = 138), n (%)"),
        CAB_SEM.replace("(n = 164)", "(n = 164), n (%)"), "Doença na\ncategoria (%)"],
       [[str(c["Nº de vasos"]), n_pct(c, COM), n_pct(c, SEM),
         num(c["% com doença na categoria"], 1)] for _, c in abas["Vasos_n_pct"].iterrows()],
       ["Porcentagens entre parênteses calculadas dentro de cada grupo (coluna).",
        f"Teste de Mann-Whitney: U = {num(mw['Valor'], 1)}; p {pval(mw['p'])}. "
        f"Correlação de Spearman com doença cardíaca: ρ = {num(sp['Valor'])}; "
        f"p {pval(sp['p'])}.", FONTE])

# ---------------------------------------------------------------------------
# Tabela 4: resumo com correção de Benjamini-Hochberg
# ---------------------------------------------------------------------------
estat = {l["Variável"]: f"U = {num(l['U de Mann-Whitney'], 1)}"
         for _, l in abas["Numericas"].iterrows()}
estat |= {l["Variável"]: f"χ² = {num(l['Qui-quadrado'])}; gl = {l['gl']}"
          for _, l in abas["Categoricas_testes"].iterrows()}
estat["Vasos_Coloridos"] = f"U = {num(mw['Valor'], 1)}"
SIMBOLO = {"r ponto-bisserial": "r", "rho de Spearman": "ρ", "V de Cramér": "V"}
tabela("tabela_4_resumo_p_corrigido.png",
       "Tabela 4. Associação de cada variável com doença cardíaca, com correção para "
       "múltiplos testes (n = 302)",
       ["Variável", "Teste", "Estatística", "Medida\nde efeito", "p", "p corrigido*"],
       [[ROTULOS[l["Variável"]].split(" (")[0],
         l["Teste"].replace("Qui-quadrado por permutação", "Qui-quadrado†"),
         estat[l["Variável"]], f"{SIMBOLO[l['Medida de efeito']]} = {num(l['Efeito'])}",
         pval(l["p original"]), pval(l["p corrigido (BH)"])]
        for _, l in abas["Resumo_p_corrigido"].iterrows()],
       ["Variáveis em ordem crescente do valor de p. r: correlação ponto-bisserial; ρ: "
        "correlação de Spearman; V: V de Cramér (sem sinal); gl: graus de liberdade. "
        "As medidas de efeito não são diretamente comparáveis entre si.",
        "* Benjamini-Hochberg, 13 testes; nível de significância de 5%. "
        "† Valor de p por permutação (100.000 permutações).", FONTE])

# ---------------------------------------------------------------------------
# Tabela 5: regressão logística
# ---------------------------------------------------------------------------
COMPARACAO = {"Sexo": "Sexo (masculino vs. feminino)",
              "Angina_Exercicio": "Angina induzida por exercício (sim vs. não)"}
reg = abas["Regressao_logistica"]
chol = reg.set_index("Variável").loc["Colesterol"]
tabela("tabela_5_regressao_logistica.png",
       "Tabela 5. Regressão logística múltipla para presença de doença cardíaca (n = 302)",
       ["Variável", "OR ajustado", "IC 95%", "p", "VIF"],
       [[COMPARACAO.get(l["Variável"],
                        f"{ROTULOS[l['Variável']].split(' (')[0]} ({l['Comparação']})"),
         num(l["OR ajustado"]),
         f"{num(l['IC 95% inf.'])} a {num(l['IC 95% sup.'])}"
         + ("*" if l["Variável"] == "Colesterol" else ""),
         pval(l["p"]), num(l["VIF"])] for _, l in reg.iterrows()],
       ["OR: odds ratio, ajustado por todas as variáveis da tabela; IC 95%: intervalo de "
        "confiança de 95%; VIF: fator de inflação da variância; FC: frequência cardíaca. "
        "Eventos: 138. Valores de p sem correção para múltiplos testes.",
        f"* Limite inferior com três casas decimais: {num(chol['IC 95% inf.'], 3)}.", FONTE])

# ---------------------------------------------------------------------------
# Tabela 6: desempenho do modelo
# ---------------------------------------------------------------------------
des = abas["Desempenho_modelo"].set_index("Medida")["Valor"]
media, dp, menor, maior, reunida, aparente, r2 = des.iloc[:7]
tabela("tabela_6_desempenho_modelo.png",
       "Tabela 6. Desempenho do modelo de regressão logística (n = 302)",
       ["Medida", "Valor"],
       [["AUC na validação cruzada, média ± DP das 10 partes", f"{num(media, 3)} ± {num(dp, 3)}"],
        ["AUC na validação cruzada, menor e maior valor", f"{num(menor, 3)} a {num(maior, 3)}"],
        ["AUC na validação cruzada, previsões reunidas", num(reunida, 3)],
        ["AUC nos dados de ajuste, sem validação", num(aparente, 3)],
        ["Pseudo-R² de McFadden", num(r2, 3)]],
       ["AUC: área sob a curva ROC; DP: desvio-padrão. Validação cruzada estratificada de "
        "10 partes. Variáveis do modelo na Tabela 5.", FONTE])
