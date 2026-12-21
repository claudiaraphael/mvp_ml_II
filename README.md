# MVP PUC (2): Classificação da participação de energia renovável por país

**Autora:** Claudia Rodrigues

Projeto da disciplina Engenharia de Sistemas de Software Inteligentes (PUC, pós-graduação). Um modelo de classificação prevê, a partir de indicadores de um país em um ano, se a energia renovável representa **30% ou mais** do consumo final de energia. O modelo é servido por uma API Flask (com Swagger) e usado por um front-end em HTML, CSS e JavaScript puro.

## Dataset

- **Global Data on Sustainable Energy** (indicadores de energia por país e ano, 2000 a 2020; 3.649 linhas e 21 colunas).
- **Cópia usada neste projeto (CSV no repositório):** [data/sustainable_energy.csv](https://github.com/claudiaraphael/mvp_ml_II/blob/master/data/sustainable_energy.csv) (lido por URL raw no notebook).
- **Fonte original (autor, URL e licença):** https://www.kaggle.com/datasets/anshtanwar/global-data-on-sustainable-energy.
- **Data de acesso:** 20/12/2026.
- São dados reais agregados por país, sem dados pessoais.

## Notebook no Google Colab

- **Abrir no Colab:** [MVP_Classificacao_Energia_Renovavel.ipynb](https://colab.research.google.com/github/claudiaraphael/mvp_ml_II/blob/master/notebook/MVP_Classificacao_Energia_Renovavel.ipynb) (o link só funciona com o notebook no GitHub; não testado).
- Para executar: `Ambiente de execução > Executar tudo`, em sessão nova. O notebook gera `model/pipeline.joblib`, `model/metadata.json` e `model/test_set.csv`, que devem ser baixados para a pasta `model/` do repositório.

## O problema e as decisões principais

- **Alvo `renovavel_alto`:** 1 se a participação de renováveis no consumo final de energia for >= 30% (43,8% de positivos). O ano 2020 foi descartado (só 1 das 175 linhas tem o alvo).
- **Entradas (11 indicadores numéricos):** acesso à eletricidade e a combustíveis limpos para cozinhar, consumo de energia por pessoa, PIB per capita e crescimento, intensidade energética, emissões de CO2, eletricidade de fósseis e nuclear, densidade e área. Os indicadores de renováveis, o país, a latitude, a longitude e o ano **não** entram.
- **Dados em painel:** o mesmo país aparece até 21 vezes e quase não muda de classe. Por isso o holdout e a validação cruzada são **agrupados por país**. Uma separação aleatória daria F1 de 0,97 contra 0,73 por país (demonstrado no notebook).

## Resultados (execução local de referência)

> Obtidos rodando o código do notebook localmente (Python 3.13, scikit-learn 1.6.1, semente 42). **A execução no Colab ainda precisa ser conferida.**

Modelo escolhido pelo F1 de validação cruzada: SVM com `log+padronização`, `C=20`, `gamma=0,01`. No holdout (687 linhas, 35 países nunca vistos): precisão 0,856, recall 0,939, F1 0,895, PR-AUC 0,902 e ROC-AUC 0,939. O F1 de validação cruzada foi 0,846 e o intervalo de 95% do F1 no holdout (bootstrap por país) vai de 0,78 a 0,97. Os quatro modelos ficam estatisticamente próximos. O modelo reconhece um perfil de país (desenvolvimento, consumo, emissões) e **não explica causas**. Detalhes e limites estão na seção 13 do notebook.

## Como rodar a aplicação

Pré-requisito: Python 3.13 (o scikit-learn 1.6.1 fixado não tem pacote para o 3.14). A partir da raiz do repositório:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash); no PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python backend/app.py
```

- **Front-end:** http://127.0.0.1:5000/ (servido pelo próprio Flask).
- **Documentação Swagger:** http://127.0.0.1:5000/openapi/swagger
- Os arquivos `model/pipeline.joblib`, `model/metadata.json` e `model/test_set.csv` precisam existir (gerados pelo notebook).
- **Se o navegador mostrar `ERR_CONNECTION_REFUSED` (-102):** o servidor não está rodando. A causa mais comum é iniciá-lo **fora do `.venv`**: o Python do sistema pode ter outro scikit-learn (testado: 1.8.0 contra 1.6.1 do modelo), e o servidor encerra na inicialização com a mensagem "Não foi possível carregar o modelo". Ative o `.venv` (o prompt mostra `(.venv)`), confira com `python -c "import sklearn; print(sklearn.__version__)"` (deve imprimir 1.6.1) e deixe o terminal do servidor aberto enquanto usa o navegador.

## API

| Rota | Descrição |
|---|---|
| `GET /saude` | Confirma que o modelo foi carregado e compara as versões do scikit-learn. |
| `GET /metadados` | Indicadores, faixas e um exemplo (usado pelo front para montar o formulário). |
| `POST /predicao` | Recebe indicadores do país e devolve a classe e a probabilidade. |

Os 11 indicadores são **opcionais**, mas pelo menos um deve ser informado; os ausentes são preenchidos pela mediana do treino (a resposta informa quantos foram). Valores fora das faixas do treino, campos desconhecidos e textos no lugar de números são rejeitados com erro 422.

```bash
curl -X POST http://127.0.0.1:5000/predicao -H "Content-Type: application/json" \
  -d '{"acesso_eletricidade": 95, "gdp_per_capita": 12000, "co2_kt": 100000}'
```

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/predicao -Method Post -ContentType "application/json" `
  -Body '{"acesso_eletricidade": 95, "gdp_per_capita": 12000, "co2_kt": 100000}'
```

## Testes

```bash
pytest
```

`tests/test_model.py` avalia o pipeline apenas no holdout salvo pelo notebook (`model/test_set.csv`) e **reprova** um modelo que fique abaixo de recall 0,89 e F1 0,85 (classe "renováveis altas"), além de conferir formato da saída, versão do scikit-learn, ausência de colunas proibidas no holdout e consistência com o `metadata.json`. Os limites ficam em constantes no topo do arquivo (**a confirmar pela autora**). Para provar que o teste funciona, `python tests/gerar_modelo_dummy.py` cria um modelo propositalmente ruim, e `MODELO_PIPELINE=<arquivo> pytest` mostra as falhas (verificado: 3 testes falham com o modelo ruim).

## Estrutura

```
├── CLAUDE.md                  # regras de trabalho e plano em fases
├── README.md
├── requirements.txt
├── requisitos_puc.md          # enunciado
├── data/                      # sustainable_energy.csv e FONTE.md
├── notebook/                  # notebook do Colab
├── model/                     # pipeline.joblib, metadata.json, test_set.csv
├── backend/app.py             # API Flask + Swagger
├── frontend/                  # index.html, style.css, script.js
└── tests/                     # test_model.py e gerar_modelo_dummy.py
```

## Segurança e anonimização

**Ponto de partida: este dataset não tem dados pessoais.** Cada linha é um país em um ano; são agregados nacionais. A Lei Geral de Proteção de Dados (Lei nº 13.709/2018) não incide sobre eles, e não há o que anonimizar neste projeto. O que segue trata de práticas aplicadas e do que mudaria num caso real.

**O que mudaria num caso real**
- Com dados de regiões pequenas, municípios ou pessoas (por exemplo, consumo de energia por domicílio), o dado poderia identificar alguém. Seria preciso base legal, minimização (usar só o necessário), agregação em grupos grandes, generalização (faixas em vez de valores exatos), k-anonimato e, se fosse divulgar contagens, ruído (privacidade diferencial).
- Se houvesse identificadores, a pseudonimização (por exemplo, hash com chave guardada à parte) continuaria sendo dado pessoal; só a anonimização, sem reversão razoável, sairia do escopo da lei.
- O arquivo do modelo também é um dado derivado do treino. Com dados pessoais ele teria de ser protegido como tal.

**Minimização e vazamento**
- `pais`, `lat` e `lon` saem do modelo porque identificam o país e permitiriam memorização, não por privacidade.
- Os indicadores de renováveis também saem: usá-los daria um modelo que parece bom e não responde à pergunta do projeto. Decidir o que estaria disponível na hora da predição é uma decisão de engenharia tão importante quanto proteger dados.

**Viés e qualidade dos dados.** Há países sem nenhum valor em várias colunas (por exemplo, 58 sem `fluxo_financeiro` e 104 sem `renov_primaria`), e o modelo preenche ausentes pela mediana. Não medimos se os ausentes se concentram em países de menor renda, mas isso pode tornar a previsão menos confiável justamente onde há menos dados. A previsão **não deve** ser usada para decisões sobre um país real sem validação adicional.

**O que a aplicação faz** (conferido no código)
- Validação de entrada por lista de permissão: faixas do treino, campos extras rejeitados, tipos conferidos (Pydantic).
- Erros sem repetir o valor enviado e sem stack trace; modo `debug` desligado.
- Os dados enviados à predição não são registrados; os logs da aplicação guardam só avisos de inicialização e o tipo de um erro inesperado.
- Dependências com versão fixada em `requirements.txt` e conferência da versão do scikit-learn na inicialização.
- Sem recursos externos: o front e a página Swagger saem do próprio Flask, na mesma origem, sem CORS aberto. O front não usa `innerHTML`, `localStorage` nem URL externa.
- O teste de desempenho funciona como portão: um modelo que não cumpra os limites não deve ser implantado.

**Limites assumidos**
- `joblib` usa `pickle`: carregar um arquivo de origem desconhecida pode executar código arbitrário. O modelo só deve ser carregado de fonte confiável.
- Não há verificação de integridade do arquivo do modelo. Uma melhoria simples seria gravar um hash SHA-256 no `metadata.json` e conferi-lo na inicialização; **não foi implementado**.
- Não há HTTPS, autenticação nem limite de requisições, e o servidor é o de desenvolvimento do Flask. É aceitável para um MVP local, não para produção.
- O log de acesso do servidor registra o endereço IP do cliente (que pode ser dado pessoal), junto com método e rota. Os dados enviados não são registrados.
- Não foi feita auditoria de vulnerabilidades das dependências.
