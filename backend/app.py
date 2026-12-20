"""Back-end Flask que serve o modelo de classificação da participação de energia renovável.

Executar a partir da raiz do repositório:
    python backend/app.py

Documentação interativa (Swagger): http://127.0.0.1:5000/openapi/swagger
"""
import json
import logging
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
import sklearn
from flask import jsonify, send_from_directory
from flask_openapi3 import Info, OpenAPI, Tag
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model, model_validator
from werkzeug.exceptions import HTTPException

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("backend")

RAIZ = Path(__file__).resolve().parent.parent
PASTA_MODELO = RAIZ / "model"
PASTA_FRONTEND = RAIZ / "frontend"

DESCRICOES = {
    "acesso_eletricidade": "Acesso à eletricidade, em % da população.",
    "acesso_cozinha_limpa": "Acesso a combustíveis limpos para cozinhar, em % da população.",
    "energia_per_capita": "Consumo de energia primária por pessoa, em kWh.",
    "gdp_per_capita": "PIB per capita, em dólares.",
    "gdp_growth": "Crescimento anual do PIB, em %.",
    "intensidade_energia": "Intensidade energética (MJ por dólar de PIB, PPP 2017).",
    "co2_kt": "Emissões de CO2, em quilotoneladas.",
    "eletr_fossil": "Eletricidade gerada a partir de combustíveis fósseis, em TWh.",
    "eletr_nuclear": "Eletricidade gerada a partir de energia nuclear, em TWh.",
    "densidade": "Densidade populacional, em pessoas por km2.",
    "area_km2": "Área territorial, em km2.",
}

EXEMPLO_ENTRADA = {
    "acesso_eletricidade": 95.0,
    "acesso_cozinha_limpa": 70.0,
    "energia_per_capita": 20000.0,
    "gdp_per_capita": 12000.0,
    "gdp_growth": 3.0,
    "intensidade_energia": 5.0,
    "co2_kt": 100000.0,
    "eletr_fossil": 30.0,
    "eletr_nuclear": 0.0,
    "densidade": 100.0,
    "area_km2": 300000.0,
}

MENSAGENS_ERRO = {
    "extra_forbidden": "Campo não reconhecido.",
    "float_parsing": "Deve ser um número.",
    "model_type": "O corpo da requisição deve ser um objeto JSON com os indicadores do país.",
    "value_error": "Informe pelo menos um indicador.",
}

MENSAGENS_HTTP = {
    404: "Recurso não encontrado.",
    405: "Método não permitido para este endereço.",
}


# ----------------------------------------------------------------- carga do modelo
def carregar_modelo(pasta):
    """Carrega o pipeline e os metadados uma única vez e confere a versão do scikit-learn."""
    metadata = json.loads((pasta / "metadata.json").read_text(encoding="utf-8"))
    try:
        pipeline = joblib.load(pasta / "pipeline.joblib")
    except Exception as erro:
        raise SystemExit(
            f"Não foi possível carregar o modelo ({type(erro).__name__}). Instalado: scikit-learn "
            f"{sklearn.__version__}; o modelo foi treinado com {metadata['versao_scikit_learn']}. "
            "Provável causa: o servidor foi iniciado fora do ambiente virtual. Ative o .venv e rode de novo "
            "(veja a seção 'Como rodar a aplicação' do README).") from erro

    if not hasattr(pipeline, "predict_proba"):
        raise RuntimeError("O modelo exportado não fornece probabilidades (predict_proba).")
    if metadata["versao_scikit_learn"] != sklearn.__version__:
        logger.warning("scikit-learn %s instalado, mas o modelo foi treinado com %s. "
                       "As previsões podem ser incorretas.", sklearn.__version__, metadata["versao_scikit_learn"])
    return pipeline, metadata


def campo(descricao, exemplo, **restricoes):
    """Campo Pydantic com descrição e exemplo (a chave `example` é a que o Swagger exibe)."""
    return Field(description=descricao, json_schema_extra={"example": exemplo}, **restricoes)


def informou_algum_indicador(self):
    """Pelo menos um indicador precisa ser informado (os ausentes são imputados pelo pipeline)."""
    if all(valor is None for valor in self.model_dump().values()):
        raise ValueError("nenhum indicador informado")
    return self


def construir_modelo_entrada(metadata):
    """Cria o modelo Pydantic de entrada a partir do metadata.json (fonte única das faixas)."""
    campos = {}
    for coluna, faixa in metadata["numericas"].items():
        descricao = f"{DESCRICOES[coluna]} Faixa aceita: {faixa['min']} a {faixa['max']}. Opcional."
        campos[coluna] = (float | None, campo(descricao, EXEMPLO_ENTRADA[coluna], default=None,
                                              ge=faixa["min"], le=faixa["max"]))

    modelo = create_model("EntradaPredicao", __config__=ConfigDict(extra="forbid"),
                          __validators__={"algum_indicador": model_validator(mode="after")(informou_algum_indicador)},
                          **campos)
    modelo.model_validate(EXEMPLO_ENTRADA)  # falha na inicialização se o exemplo divergir do modelo
    return modelo


PIPELINE, METADATA = carregar_modelo(PASTA_MODELO)
EntradaPredicao = construir_modelo_entrada(METADATA)
COLUNAS_ENTRADA = METADATA["colunas_entrada"]
INDICE_CLASSE_POSITIVA = list(PIPELINE.classes_).index(METADATA["classe_positiva"])


# ----------------------------------------------------------------- modelos de resposta
class RespostaPredicao(BaseModel):
    classe_prevista: Literal[0, 1] = campo(
        "1 se o modelo prevê participação de renováveis de 30% ou mais, 0 caso contrário.", 1)
    rotulo: Literal["renovavel_alto", "renovavel_baixo"] = campo("Rótulo da classe prevista.", "renovavel_alto")
    probabilidade_renovavel_alto: float = campo(
        "Probabilidade estimada da classe 'alto'. Funciona como uma pontuação: a classe é decidida pelo modelo "
        "(`predict`), e por isso pode haver caso raro de classe 1 com probabilidade abaixo de 0,5.", 0.87, ge=0, le=1)
    indicadores_ausentes: int = campo("Quantos indicadores não foram informados e foram preenchidos pela mediana "
                                      "do treino.", 0, ge=0)
    modelo: str = campo("Algoritmo do modelo em uso.", "SVM")


class RespostaSaude(BaseModel):
    status: Literal["ok"] = Field(description="Indica que a API está no ar e o modelo foi carregado.")
    modelo: str = Field(description="Algoritmo do modelo carregado.")
    versao_scikit_learn_treino: str = Field(description="Versão do scikit-learn usada no treino.")
    versao_scikit_learn_atual: str = Field(description="Versão do scikit-learn instalada no servidor.")
    versoes_compativeis: bool = Field(description="False se as duas versões forem diferentes.")


class CampoNumerico(BaseModel):
    minimo: float = Field(description="Menor valor aceito (mínimo observado no treino).")
    maximo: float = Field(description="Maior valor aceito (máximo observado no treino).")
    descricao: str = Field(description="Significado do indicador.")


class RespostaMetadados(BaseModel):
    modelo: str = Field(description="Algoritmo do modelo em uso.")
    definicao_alvo: str = Field(description="O que a classe 'alto' significa.")
    colunas: list[str] = Field(description="Indicadores da predição, na ordem usada no treino.")
    numericas: dict[str, CampoNumerico] = Field(description="Faixa e descrição de cada indicador.")
    exemplo: dict[str, float] = Field(description="Exemplo de entrada válida.")


class DetalheErro(BaseModel):
    campo: str = Field(description="Nome do campo com problema.")
    mensagem: str = Field(description="Descrição do problema, em português.")


class ErroValidacao(BaseModel):
    erro: str
    detalhes: list[DetalheErro]


# ----------------------------------------------------------------- tratamento de erros
def traduzir_erro(erro):
    """Converte um erro do Pydantic em (campo, mensagem em português), sem repetir o valor enviado."""
    campo_erro = ".".join(str(parte) for parte in erro["loc"]) or "corpo"
    tipo, contexto = erro["type"], erro.get("ctx", {})
    if tipo in ("greater_than_equal", "less_than_equal"):
        limite = contexto.get("ge", contexto.get("le"))
        mensagem = f"Deve ser {'maior' if tipo == 'greater_than_equal' else 'menor'} ou igual a {limite}."
    else:
        mensagem = MENSAGENS_ERRO.get(tipo, "Valor inválido.")
    return {"campo": campo_erro, "mensagem": mensagem}


def resposta_erro_validacao(erro: ValidationError):
    """Resposta 422 enxuta: lista de campos com problema, sem devolver os valores enviados."""
    corpo = {"erro": "Dados de entrada inválidos.", "detalhes": [traduzir_erro(e) for e in erro.errors()]}
    resposta = jsonify(corpo)
    resposta.status_code = 422
    return resposta


# ----------------------------------------------------------------- aplicação
info = Info(
    title="API de previsão da participação de energia renovável",
    version="1.0.0",
    description=("Prevê se a energia renovável representa 30% ou mais do consumo final de energia de um país, "
                 "a partir de indicadores de acesso à energia, economia, consumo e emissões (sem usar indicadores "
                 "de renováveis). Dataset *Global Data on Sustainable Energy* (dados reais agregados por país, "
                 "2000 a 2019). **Mede um perfil de país, não explica causas**, e vale para países como os do "
                 "treino."),
)
app = OpenAPI(
    __name__,
    info=info,
    validation_error_status=422,
    validation_error_model=ErroValidacao,
    validation_error_callback=resposta_erro_validacao,
    static_folder=str(PASTA_FRONTEND),
    static_url_path="/static",
)


def montar_metadados(metadata):
    """Descreve os indicadores da predição (faixas e exemplo) para o front montar o formulário."""
    numericas = {
        coluna: CampoNumerico(minimo=faixa["min"], maximo=faixa["max"], descricao=DESCRICOES[coluna])
        for coluna, faixa in metadata["numericas"].items()
    }
    return RespostaMetadados(
        modelo=metadata["modelo"],
        definicao_alvo=metadata["definicao_alvo"],
        colunas=metadata["colunas_entrada"],
        numericas=numericas,
        exemplo=EXEMPLO_ENTRADA,
    ).model_dump()


METADADOS_FORMULARIO = montar_metadados(METADATA)

tag_saude = Tag(name="Saúde", description="Verificação do funcionamento da API.")
tag_metadados = Tag(name="Metadados", description="Descrição dos campos aceitos pela predição.")
tag_predicao = Tag(name="Predição", description="Previsão da participação de renováveis com o modelo treinado.")


@app.get("/saude", tags=[tag_saude], summary="Verifica se a API está no ar",
         responses={"200": RespostaSaude})
def saude():
    """Confirma que o modelo foi carregado e mostra a compatibilidade de versões do scikit-learn."""
    return RespostaSaude(
        status="ok",
        modelo=METADATA["modelo"],
        versao_scikit_learn_treino=METADATA["versao_scikit_learn"],
        versao_scikit_learn_atual=sklearn.__version__,
        versoes_compativeis=METADATA["versao_scikit_learn"] == sklearn.__version__,
    ).model_dump()


@app.get("/metadados", tags=[tag_metadados], summary="Lista os indicadores, faixas e um exemplo",
         responses={"200": RespostaMetadados})
def metadados():
    """Fornece ao front-end as faixas numéricas e um exemplo, lidos do metadata.json."""
    return METADADOS_FORMULARIO


@app.post("/predicao", tags=[tag_predicao], summary="Prevê se a participação de renováveis é alta",
          responses={"200": RespostaPredicao, "422": ErroValidacao})
def prever(body: EntradaPredicao):
    """Recebe indicadores do país e devolve a classe prevista e a probabilidade da classe 'alto'.

    Os 11 indicadores são opcionais, mas pelo menos um deve ser informado; os ausentes são preenchidos pela
    mediana do treino (quanto mais ausentes, menos confiável a previsão). As faixas são as observadas no treino;
    valores fora delas são rejeitados com erro 422.
    """
    entrada = pd.DataFrame([body.model_dump()], columns=COLUNAS_ENTRADA).astype("float64")
    classe = int(PIPELINE.predict(entrada)[0])
    probabilidade = float(PIPELINE.predict_proba(entrada)[0, INDICE_CLASSE_POSITIVA])
    return RespostaPredicao(
        classe_prevista=classe,
        rotulo="renovavel_alto" if classe == 1 else "renovavel_baixo",
        probabilidade_renovavel_alto=round(probabilidade, 4),
        indicadores_ausentes=int(entrada.isna().sum(axis=1).iloc[0]),
        modelo=METADATA["modelo"],
    ).model_dump()


@app.route("/", methods=["GET"])
def pagina_inicial():
    """Serve o front-end estático (pasta frontend/)."""
    return send_from_directory(PASTA_FRONTEND, "index.html")


@app.errorhandler(Exception)
def tratar_erro_inesperado(erro):
    """Nunca expõe detalhes internos: registra só o tipo do erro, sem dados da requisição."""
    if isinstance(erro, HTTPException):
        resposta = jsonify({"erro": MENSAGENS_HTTP.get(erro.code, "Requisição inválida.")})
        resposta.status_code = erro.code
        return resposta
    logger.error("Erro inesperado (%s).", type(erro).__name__)
    resposta = jsonify({"erro": "Erro interno ao processar a requisição."})
    resposta.status_code = 500
    return resposta


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
