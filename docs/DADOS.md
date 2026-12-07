# Dados

## Origem e licença

- **Base:** Heart Disease, subconjunto Cleveland, UCI Machine Learning Repository.
- **Endereço:** <https://archive.ics.uci.edu/dataset/45/heart+disease>
- **Licença:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br). Permite compartilhar e adaptar, com citação da fonte.
- **Privacidade:** `dados/heart.csv` não tem nomes, documentos nem outros identificadores diretos.

**Como citar:**

> Janosi A, Steinbrunn W, Pfisterer M, Detrano R. Heart Disease [conjunto de dados na Internet]. Irvine (CA): UCI Machine Learning Repository; 1989. Disponível em: https://doi.org/10.24432/C52P4X

## Versão usada

`dados/heart.csv` é uma versão adaptada, distribuída como material de um curso de extensão da PUCRS. Em relação ao original, tem nomes de colunas em português, categorias recodificadas e desfecho com dois valores. As variáveis estão descritas em [Dicionario_de_Variaveis.md](../dados/Dicionario_de_Variaveis.md).

## Observações

- **Registros:** o original tem 303 pacientes e alguns valores ausentes. Esta versão tem 302 e nenhum ausente, sem documentação de como foi preparada.
- **"Talassemia":** no original, a variável se chama `thal` e tem as categorias normal, defeito fixo e defeito reversível, próprias da cintilografia com tálio. O nome "Talassemia" provavelmente é um erro de tradução, mantido aqui para corresponder ao arquivo.
- **Código do desfecho:** aqui, 1 significa doença presente. Algumas versões do `heart.csv` na internet usam o código invertido.
- **Licença no dicionário:** o dicionário do curso informa "domínio público", mas a licença publicada pelo UCI é a CC BY 4.0.
