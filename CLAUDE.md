# CLAUDE.md — MVP PUC (2): Classificação da participação de energia renovável por país e ano

Repositório: https://github.com/claudiaraphael/mvp_ml_II.git (remoto `origin` já configurado; branch local `master`, ainda sem commits).
Idioma: tudo em português (código, comentários, textos do notebook, README). Nomes de variáveis e funções em inglês ou português, mas consistentes. Os nomes das colunas do dataset ficam como estão (inglês).

Fonte dos requisitos: `requisitos_puc.md` (enunciado da PUC, cópia do projeto anterior). Em caso de conflito entre este arquivo e o enunciado, vale o enunciado, e você me avisa.

Este projeto repete o fluxo do MVP anterior (classificação de sucesso de títulos de streaming, em `../`), agora com um dataset **real**. As regras de trabalho são as mesmas.

---

## 1. Regras de trabalho (valem para todas as fases)

1. **Não escreva código antes de eu aprovar o plano da fase.** Em cada fase: primeiro apresente o que pretende fazer, quais arquivos vai criar ou alterar e quais decisões estão em aberto. Só depois de eu dizer "aprovado" você escreve.
2. **Uma fase por vez.** Ao terminar uma fase, pare, resuma o que mudou e espere minha revisão. Não avance sozinho.
3. **Nenhum commit, push, merge ou alteração de histórico git (inclui `git init`).** Os commits são meus. Você pode rodar `git status` e `git diff` para olhar, e pode sugerir mensagens de commit no texto da resposta.
4. **Explique cada decisão técnica em poucas linhas.** Se houver alternativa razoável, diga qual escolheu e por quê.
5. **Seja honesto sobre incerteza.** Se não verificou algo, diga que não verificou. Não invente métricas, nomes de colunas, valores ou resultados: leia os arquivos e rode o código antes de afirmar.
6. **Respostas concisas, sem emojis, sem suavizar problemas.** Aponte erros meus e seus de forma direta.
7. **Escopo fechado.** Não adicione bibliotecas, frameworks, banco de dados, autenticação ou funcionalidades que não estejam neste plano sem perguntar. É um MVP.
8. **Pergunte antes de baixar arquivos ou instalar pacotes.** Informe nome, origem e tamanho.
9. **Não mexa em nada fora desta pasta do projeto.** A pasta pai (`../`) é o MVP anterior e não deve ser alterada; só leitura, para consulta.
10. **Reprodutibilidade:** seeds fixas, versões de bibliotecas fixadas em `requirements.txt`.
11. **Não confie em nenhuma documentação do dataset sem conferir nos dados.** Este dataset não veio com README conferido (ver seção 2).
12. **Comandos longos:** divida em partes independentes e rode em paralelo; scripts de verificação devem terminar em cerca de 1 minuto.

---

## Estado atual

- **Fase 0 (preparação) feita, aguardando minha revisão.** Criados: `CLAUDE.md`, `.gitignore`, `requirements.txt` (cópia do projeto anterior, mesmas versões), `requisitos_puc.md` (cópia) e as pastas `data/`, `notebook/`, `model/`, `backend/`, `frontend/`, `tests/` (cada uma com `.gitkeep`).
- **Git:** `git init` feito e `origin` ligado ao remoto acima (a pedido meu). Nenhum commit nem push. A pasta fica dentro da pasta do projeto anterior, que a vê como repositório aninhado.
- **Ainda não criados:** `.venv` (a criar na Fase 0 com minha aprovação), `README.md`, qualquer código.
- **Fase 1 APROVADA por mim (decisões abaixo). Próxima: Fase 2 (notebook).** Pendentes minhas, sem bloquear a Fase 2: fonte/autor/licença/URL (`data/FONTE.md` e README), confirmar que o dataset não foi usado na disciplina, commit do `git mv` do CSV.
- **Decisões aprovadas na Fase 1:**
  - **Alvo `renovavel_alto`** (coluna criada no notebook): 1 se `renov_final` >= 30, senão 0. `renov_final` é a coluna "Renewable energy share in the total final energy consumption (%)". Unidade de análise: uma linha = um país em um ano. Linhas sem `renov_final` são removidas.
  - **Ano 2020 descartado** (só 1 linha tem o alvo).
  - **Divisão e validação agrupadas por país** (`pais` como grupo); nenhum país no treino e no teste ao mesmo tempo.
  - **Features (11):** `acesso_eletricidade`, `acesso_cozinha_limpa`, `energia_per_capita`, `gdp_per_capita`, `gdp_growth`, `intensidade_energia`, `co2_kt`, `eletr_fossil`, `eletr_nuclear`, `densidade` (convertida de texto), `area_km2`. Nulos imputados dentro do pipeline.
  - **Descartadas:** `renov_primaria`, `baixo_carbono_pct`, `eletr_renov`, `cap_renov_per_capita` (indicadores de renováveis: a pergunta é prever sem eles); `fluxo_financeiro` (57% nulos); `pais`, `lat`, `lon` (identificam o país); `ano` (não informa, AUC 0,52).
  - Nomes curtos das colunas usados nas análises: ver `CURTO` nos scripts da Fase 1 (a replicar no notebook).
- **Fase 2, estado (escrita e testada localmente; aguarda eu rodar no Colab e aprovar).** `notebook/MVP_Classificacao_Energia_Renovavel.ipynb` (38 células, sem saídas salvas). Decisões aprovadas: holdout com `StratifiedGroupKFold` (1 dobra de 5), variante `log+padronização` na comparação de escalas, imputação por mediana sem indicador, demonstração aleatório x por país, bootstrap por país, `test_set.csv` sem `pais`. Execução local (Python 3.13, scikit-learn 1.6.1, semente 42, 31 s, determinística em duas execuções): 3.454 linhas, 175 países, 43,8% positivos; treino 2.767 linhas/140 países, teste 687 linhas/35 países. Escolhido pelo F1 de CV: SVM, `log+padronização`, `C=20`, `gamma=0,01`, F1 (CV) 0,846. Holdout: precisão 0,856, recall 0,939, F1 0,895, PR-AUC 0,902, ROC-AUC 0,939 (matriz: 328 VN, 49 FP, 19 FN, 291 VP); intervalo de 95% do F1 por país: 0,777 a 0,975. Os outros três modelos têm F1 de holdout entre 0,857 e 0,904, com intervalos sobrepostos. Demonstração: árvore F1 0,971 com split aleatório contra 0,729 por país. **Atenção:** os 4 modelos ficaram na borda da grade (KNN k=51, árvore profundidade 3, NB var_smoothing 0,1, SVM C=20); registrado no notebook, grade não ampliada. **Não verificado:** execução no Colab (`model/` local foi gerado no desktop, não commitado); seção 14 do notebook é um esboço (Fase 6).
- **Fases 3 a 7 feitas em bloco, por prazo (20/12/2026), sem o plano individual por fase; aguardam minha revisão.** Back-end `backend/app.py` (adaptado do projeto anterior; 11 indicadores **opcionais**, pelo menos 1; ausentes imputados pelo pipeline; rotas `/saude`, `/metadados`, `/predicao`), front `frontend/` (formulário montado de `/metadados`), `tests/test_model.py` e `tests/gerar_modelo_dummy.py`, `README.md` completo com a seção de segurança (Fase 6). Verificado localmente com o modelo gerado no desktop: cliente de teste do Flask (200/422 nos casos esperados, 22 extremos aceitos, Swagger e estáticos 200), `node --check` do JS, `pytest` 10/10, modelo dummy falha em 3 testes. **Não verificado:** navegador, `curl`/`Invoke-RestMethod` do README, execução no Colab. **Limites do PyTest a confirmar por mim:** recall >= 0,89 e F1 >= 0,85 (propostos pelo Claude, ~0,05 abaixo do SVM local); se o Colab gerar outro modelo, reavaliar. A seção 14 do notebook continua esboço (a reflexão completa está no README); atualizar depois de salvar a cópia do Colab no GitHub, para não conflitar. Pendente: meu nome no README, link da fonte do dataset, confirmar uso na disciplina.
- **Resultados da inspeção da Fase 1** (20/12/2026, `.venv` do projeto): CSV movido com `git mv` para `data/sustainable_energy.csv` (ainda não commitado); `data/FONTE.md` criado com placeholders. Achados medidos (20/12/2026, `.venv` do projeto):
  - **Estrutura:** 3.649 linhas, 0 duplicatas (nem por país+ano), 176 entidades, nenhum agregado do tipo "World"/região (o "South Africa" casou só no filtro de texto). `Density` é texto com separador de milhar (105 linhas com vírgula); 1 não converte (French Guiana, nulo). 1 valor de `baixo_carbono_pct` = 100,00001 (Bhutan 2005). Nenhum percentual negativo.
  - **Ano 2020 é inutilizável para o alvo:** só 1 das 175 linhas tem `renov_final` (81,9); 2019 tem 174. O "100% positivos em 2020" é artefato. As colunas `fluxo_financeiro`, `renov_final` e `intensidade_energia` têm 1 valor em 2020. Recomendação: descartar 2020 (ou ao menos as linhas sem alvo).
  - **Alvo `renov_final >= 30`:** 43,8% de positivos (194 nulos no alvo; Albania não tem nenhum valor). Taxa por ano estável (46% em 2000, 41% em 2019). **Alvo quase constante por país:** 84 países sempre negativos, 61 sempre positivos, só 30 mistos; 83% das linhas estão em países constantes; 87,8% da variância do alvo é entre países. Consequência: o desempenho de uma divisão aleatória (ou temporal) seria dominado por "reconhecer o país"; a divisão por país é a que mede algo real.
  - **Nulos:** `renov_primaria` 58,6% (104 países sem nenhum valor), `fluxo_financeiro` 57,2% (58 países sem nenhum), `cap_renov_per_capita` 25,5% (45 países sem nenhum), `co2_kt` 11,7%. Só 343 linhas completas; 2.082 sem as duas colunas com mais de 50% de nulos.
  - **Vazamento:** nenhuma feature isolada separa o alvo quase perfeitamente. Maior AUC univariada: `acesso_cozinha_limpa` 0,879, `acesso_eletricidade` 0,874, `energia_per_capita` 0,874, `renov_primaria` 0,853, `gdp_per_capita` 0,848. Spearman com `renov_final`: `renov_primaria` 0,79, `baixo_carbono_pct` 0,50, `eletr_renov` 0,14, `cap_renov_per_capita` 0,04. Ou seja, o que eu previa como vazamento forte (seção 5, Fase 1) **não se confirmou** em `eletr_renov` e `cap_renov_per_capita`; só `renov_primaria` é conceitualmente o mesmo indicador (outra métrica de participação) e `baixo_carbono_pct` é parente próximo. `Year` (AUC 0,52) e `lon` (0,50) não informam; `lat` (0,725) informa e é proxy do país (174 pares lat/lon únicos para 174 países).
  - **Não fiz:** nenhum modelo ajustado; AUC univariada é só estatística descritiva.
- **Dataset:** confirmar comigo que não foi usado na disciplina (Fase 1).

---

## 2. Dataset

**Arquivo:** `global-data-on-sustainable-energy (1).csv` (a mover para `data/`). Origem provável: Kaggle, "Global Data on Sustainable Energy" (compilação de séries de indicadores de energia, em geral derivadas do Banco Mundial e do Our World in Data). **A fonte, o autor e a licença não foram confirmados**: preciso informar a URL e a licença; não inventar.

**Natureza:** dados **reais e agregados por país e ano**; sem dados pessoais. Isso muda a Fase 6 em relação ao projeto anterior (aqui há dados reais, mas agregados, de países).

**Verificado nos dados (rodado em 20/12/2026, a refazer na Fase 1):**
- 3.649 linhas, 21 colunas, separador `,`, 0 linhas duplicadas.
- 176 entidades, anos 2000 a 2020. 172 entidades têm 21 anos; 2 têm 14, 1 tem 8 e 1 tem 1 (painel quase balanceado).
- **Valores ausentes relevantes** (% de nulos): `Financial flows to developing countries (US $)` 57,2; `Renewables (% equivalent primary energy)` 58,6; `Renewable-electricity-generating-capacity-per-capita` 25,5; `Value_co2_emissions_kt_by_country` 11,7; `gdp_growth` 8,7; `gdp_per_capita` 7,7; `Energy intensity level...` 5,7; `Renewable energy share in the total final energy consumption (%)` 5,3; `Access to clean fuels for cooking` 4,6; `Electricity from nuclear (TWh)` 3,5; demais abaixo de 1,5.
- A coluna `Density\n(P/Km2)` aparece como texto (`object`), provavelmente com separador de milhar: converter para número. O nome tem uma quebra de linha (ou `\n` literal) no cabeçalho: renomear ao carregar.
- Não existe coluna-alvo: **o alvo será criado** (ver Fase 1).

**Característica estrutural: dados em painel.** Cada país aparece até 21 vezes, e linhas do mesmo país são muito parecidas entre si. Um `train_test_split` aleatório mistura anos do mesmo país no treino e no teste e **infla o desempenho** (vazamento por entidade). O desenho de avaliação precisa respeitar isso (ver Fase 2).

---

## 3. Requisitos do enunciado (resumo para conferência)

Mesmos do projeto anterior. Disciplina: Engenharia de Sistemas de Software Inteligentes (PUC, pós-graduação).

| Item | Pontos |
|---|---|
| Notebook roda sem erros no Colab, do início ao fim | 1,0 |
| Processo de criação do modelo e documentação (texto explicando cada etapa e decisão) | 2,0 |
| Análise de resultados e conclusão no fim do notebook | 1,0 |
| Integração do modelo com a aplicação full stack | 2,0 |
| Teste automatizado PyTest de desempenho do modelo | 1,0 |
| Código limpo, capricho e qualidade (boas práticas de Python) | 1,0 |

- Dataset de classificação, **diferente dos vistos na disciplina**, carregado por URL dentro do notebook.
- Notebook no Colab com pipelines do Scikit-Learn: holdout, normalização vs padronização, KNN, Árvore, Naive Bayes e SVM, otimização com validação cruzada, avaliação, exportação.
- Full stack: back-end carrega o modelo, front-end recebe dados e mostra a predição.
- PyTest com limiares meus que impeçam a implantação de um modelo ruim.
- Item 6: reflexão sobre segurança e anonimização aplicada ao problema.
- Entrega: link do repositório público no GitHub com notebook, código e testes.
- **Stack:** Python, Scikit-Learn, Flask com Flask-OpenAPI3 (Swagger), HTML + CSS + JavaScript puro, PyTest.

---

## 4. Estrutura do repositório

```
<raiz do projeto>/
├── CLAUDE.md
├── README.md
├── requirements.txt
├── requisitos_puc.md
├── .gitignore
├── data/                      # CSV (nome limpo) e documentação da fonte
├── notebook/                  # notebook do Colab
├── model/                     # pipeline.joblib, metadata.json, test_set.csv
├── backend/                   # app.py
├── frontend/                  # index.html, style.css, script.js
└── tests/                     # test_model.py
```

---

## 5. Fases

Cada fase termina com um **ponto de parada**: resumo do que foi feito e espera pela minha aprovação.

### Fase 0 — Preparação
- Feito: pastas, `.gitignore`, `requirements.txt`, `CLAUDE.md`, `requisitos_puc.md`.
- A fazer (com minha aprovação): criar `.venv` e instalar o `requirements.txt` (mesmas versões do projeto anterior, já conferidas contra o Colab); decidir onde fica o repositório git (ver seção 7).
- **Critério de saída:** ambiente instalável, sem código de modelo.

### Fase 1 — Inspeção dos dados e definição do alvo (sem modelagem)
- Refazer as checagens da seção 2 no ambiente do projeto; mover/renomear o CSV para `data/`; confirmar tipos reais (inclusive `Density`).
- Lembrar-me de confirmar que o dataset não foi usado na disciplina e de informar fonte, autor e licença.
- **Definir o alvo (decisão minha, você recomenda com números).** Candidato recomendado: `renovavel_alto` = 1 se `Renewable energy share in the total final energy consumption (%)` >= 30. Positivos medidos: 43,8% (limiar 30), 53,6% (20), 34,8% (40), 27,8% (50). Alternativa: `acesso_eletricidade_baixo` = 1 se `Access to electricity (% of population)` < 90 (38,5% positivos). As linhas com nulo no alvo são removidas (5,3% no candidato recomendado).
- **Vazamento de alvo (verificar com números, decidir comigo):** colunas que são o alvo reescrito ou quase isso. Para o alvo recomendado: `Renewables (% equivalent primary energy)`, `Low-carbon electricity (% electricity)`, `Electricity from renewables (TWh)` e `Renewable-electricity-generating-capacity-per-capita` medem a mesma coisa por outro ângulo; mostrar correlação e capacidade de separar o alvo sozinhas e propor quais saem.
- **Colunas de identificação e tempo:** `Entity` (identifica o país; permitiria memorizar) e `Year`; `Latitude`/`Longitude` identificam o país indiretamente. Mostrar evidência e recomendar, sem decidir por mim.
- Discutir o momento da predição: o que se sabe quando se quer prever (ex.: indicadores econômicos e de acesso, sem as variáveis de energia renovável).
- Mostrar o plano de tratamento dos nulos (imputação **dentro do pipeline**, nunca no dataset inteiro) e de `Financial flows` e `Renewables (% equivalent primary energy)` (mais da metade nulos: descartar ou manter com indicador de ausência).
- **Entrega:** resumo curto + lista de colunas finais (features e alvo). Nada de treino.
- **Parada:** eu aprovo alvo, colunas e decisões.

### Fase 2 — Notebook no Colab (4 pontos)
Seções, cada uma com célula de texto antes do código:
1. Contexto do problema e objetivo. Dizer que os dados são reais, agregados por país e ano, e de que fonte.
2. Carga por URL raw do GitHub (depende do push do CSV).
3. Análise exploratória enxuta (balanceamento, distribuições, nulos, relação das features com o alvo).
4. Decisão sobre colunas: identificadores, vazamento do alvo, justificativa.
5. **Separação holdout respeitando o painel:** dividir **por país** (`GroupShuffleSplit` ou `GroupKFold` com `Entity` como grupo), de modo que nenhum país apareça no treino e no teste. Estratificação pelo alvo é desejável, mas o agrupamento tem prioridade; explicar a escolha. **Salvar o teste em `model/test_set.csv`.** (Se eu preferir prever "o próximo ano de países já vistos", usar divisão temporal; decisão minha na Fase 1.)
6. Pré-processamento em `ColumnTransformer` dentro de `Pipeline`: `SimpleImputer` (mediana) + escala nas numéricas, OneHotEncoder nas categóricas (se houver). Comparar MinMaxScaler e StandardScaler. Tratar `handle_unknown` de forma consciente.
7. Modelagem: KNN, DecisionTree, Naive Bayes (variante justificada) e SVM, cada um em pipeline.
8. Baseline com validação cruzada **agrupada por país** (`StratifiedGroupKFold` ou `GroupKFold`), com e sem escala.
9. Otimização de hiperparâmetros (`GridSearchCV` com `cv` agrupado), grids pequenos.
10. Métrica de seleção: F1 da classe positiva, reportando também precisão, recall, PR-AUC, ROC-AUC e matriz de confusão. Com ~44% de positivos, a acurácia é menos enganosa que no projeto anterior, mas continua sendo só um complemento. Justificar.
11. Avaliação final no holdout e comparação dos 4 modelos.
12. Exportação do pipeline completo e de `model/metadata.json` (versões, colunas, faixas das numéricas, métricas, critério do alvo e limiar).
13. Análise de resultados, pontos de atenção e conclusão: dados em painel, correlação não é causalidade, limites de generalizar para outros países.
14. Reflexão sobre segurança (Fase 6).

**Regras do notebook:** imputador, escalonador e encoder só no treino (dentro do pipeline); nada de `fit` no dataset inteiro; roda do início ao fim em sessão nova do Colab; funções onde fizer sentido; texto conta uma história contínua.
**Parada:** eu rodo em uma sessão nova do Colab e aprovo.

### Fase 3 — Back-end Flask (2 pontos, junto com a Fase 4)
Igual ao projeto anterior (reaproveitar a estrutura de `../backend/app.py` como referência de leitura, sem copiar sem revisar):
- Carregar `pipeline.joblib` uma vez; conferir a versão do scikit-learn contra o `metadata.json`.
- Flask-OpenAPI3 com modelos Pydantic gerados do `metadata.json`; `POST /predicao`, `GET /saude`, `GET /metadados`; Swagger em `/openapi/swagger`.
- Validação de campos, tipos e faixas; **atenção a nulos:** o modelo aceita valores ausentes (imputação no pipeline), então decidir comigo quais campos são opcionais.
- Erros 400/422 sem stack trace; não registrar em log os dados enviados.
- O Flask serve `frontend/`.
- **Parada:** eu testo por Swagger, `curl` ou front.

### Fase 4 — Front-end (HTML, CSS, JS puro)
Formulário montado em JS a partir de `/metadados`, `fetch` na predição, resultado em linguagem clara (ex.: "participação de renováveis provavelmente alta"), tratamento de erro, aviso visível sobre o que o modelo representa. **Parada:** eu uso de ponta a ponta no navegador.

### Fase 5 — Teste PyTest (1 ponto)
- `tests/test_model.py` carrega `model/pipeline.joblib` e `model/test_set.csv`: modelo carrega, formato da saída, consistência com o `metadata.json`, e recall e F1 da classe positiva acima de limites meus (constantes no topo, com margem pequena sobre o resultado do notebook).
- Prova de que funciona: rodar com `DummyClassifier` e com "sempre positivo" e mostrar que falha. Modelo candidato via variável de ambiente.
- **Parada:** eu aprovo os limites.

### Fase 6 — Item 6: segurança e anonimização
Reflexão curta e específica, no notebook e no README. Diferença em relação ao projeto anterior: **os dados são reais, mas agregados por país, sem dados pessoais**; dizer isso com clareza e não fingir que há dado pessoal. Pontos: agregação como forma de anonimização (e o risco de reidentificação ser baixo em países, mas não em regiões pequenas); minimização; `Entity`/coordenadas como identificadores; licença e uso da fonte; erro e viés (países com dados ausentes são justamente os menos desenvolvidos: o modelo pode ser pior onde mais importa); não registrar entradas em log; validação de entrada; `joblib` só de fonte confiável; hash do modelo descrito (não implementado, salvo decisão minha); dependências fixas. **Parada:** eu reviso o texto.

### Fase 7 — README e entrega
README (objetivo, dataset e fonte, Colab, execução, API, testes, estrutura, segurança). Checklist: repositório público, CSV commitado e URL raw funcionando, notebook abre no Colab e roda em sessão nova, link funciona em aba anônima, `requirements.txt` instalável, clone limpo passa no `pytest`.

---

## 6. Armadilhas conhecidas (verificar sempre)

- **Vazamento por entidade (painel):** split aleatório coloca o mesmo país no treino e no teste. Usar divisão e validação cruzada **agrupadas por país**.
- **Vazamento de alvo:** colunas de energia renovável que reescrevem o alvo (ver Fase 1). Medir, não presumir.
- Vazamento por identificadores: `Entity`, `Latitude`, `Longitude` (identificam o país) e `Year` (tendência temporal).
- Vazamento por pré-processamento: imputador, escalonador ou encoder ajustados fora do pipeline ou no dataset inteiro.
- **Imputação:** com 25% a 59% de nulos em algumas colunas, a imputação por mediana pode dominar o sinal. Reportar o que foi imputado.
- Alvo criado a partir de um limiar arbitrário: o resultado depende do limiar. Mostrar a sensibilidade (20/30/40/50) no notebook.
- Dado numérico guardado como texto (`Density`).
- Grid de SVM grande demais, que trava o Colab.
- Versão do scikit-learn diferente entre Colab e back-end.
- Categorias ou faixas do front diferentes das do treino.
- Notebook que depende de arquivo local, e não da URL raw.
- Esquecer de salvar o holdout antes de qualquer tuning.
- Confiar em documentação do dataset sem conferir.
- Concluir causalidade ("o que faz um país ter mais renováveis") a partir de correlação.

---

## 7. Decisões em aberto

| Decisão | Fase |
|---|---|
| Fonte, autor, licença e URL do dataset (você informa) | 1 |
| Confirmar que o dataset não foi usado na disciplina | 1 |
| Definição do alvo e limiar (recomendado: renovável >= 30%) | 1 |
| Quais colunas saem por vazamento de alvo; o que fazer com `Entity`, `Year`, coordenadas | 1 |
| Tipo de divisão: por país (recomendado) ou temporal | 1 |
| Onde fica o repositório git: esta pasta está **dentro** do repositório do projeto anterior (hoje aparece como não rastreada lá). Opções: mover para fora de `mvp ml puc/` e criar um repositório novo (recomendado), ou ignorar a pasta no repositório antigo | 0 |
| Nome do repositório e URL raw do CSV | 7 |
| Nulos: campos opcionais ou obrigatórios na API | 3 |
| Limites numéricos do PyTest | 5 |
