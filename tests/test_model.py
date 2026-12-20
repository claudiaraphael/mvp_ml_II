"""Teste automatizado de desempenho do modelo de participação de energia renovável.

Serve de portão antes de colocar um modelo em uso: se um modelo novo não atingir os limites abaixo,
os testes falham e o modelo não deve ser implantado.

Executar a partir da raiz do repositório:
    pytest

Para avaliar um modelo candidato sem substituir o atual, informe o caminho dele:
    MODELO_PIPELINE=caminho/do/candidato.joblib pytest            (bash)
    $env:MODELO_PIPELINE="caminho\\do\\candidato.joblib"; pytest   (PowerShell)

O teste não treina nada. Ele avalia o pipeline apenas no holdout salvo pelo notebook (model/test_set.csv),
que foi separado antes de qualquer ajuste de hiperparâmetros.
"""
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
import sklearn
from sklearn.metrics import f1_score, recall_score

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO_PIPELINE = Path(os.environ.get("MODELO_PIPELINE", RAIZ / "model" / "pipeline.joblib"))
CAMINHO_METADATA = RAIZ / "model" / "metadata.json"
CAMINHO_HOLDOUT = RAIZ / "model" / "test_set.csv"

ALVO = "renovavel_alto"

# --- Limites de desempenho (classe positiva, "renováveis altas", no holdout) --------------------------
# Critério: ficam cerca de 0,05 abaixo do resultado do notebook (SVM: recall 0,939 e F1 0,895; a árvore, o
# pior dos quatro, teve F1 0,857). O holdout é fixo (35 países), então a margem não cobre ruído de amostragem:
# ela cobre um modelo novo um pouco pior. LIMITES A CONFIRMAR PELA AUTORA.
RECALL_MINIMO = 0.89
# O F1 também precisa ficar acima de 0,85, bem acima do F1 de um modelo que chama todo país de "alto"
# (recall 1,0 com precisão igual à taxa de positivos, 0,451, F1 de cerca de 0,62). O recall sozinho não pega esse caso.
F1_MINIMO = 0.85

# --- Verificações do holdout ---------------------------------------------------------------------------
# 20% dos países (35 de 175), com a proporção de positivos próxima de 45% por causa da estratificação.
LINHAS_ESPERADAS_HOLDOUT = 687
PROPORCAO_POSITIVOS_ESPERADA = 0.451
TOLERANCIA_PROPORCAO = 0.01
# Colunas que nunca podem estar no holdout de entrada: identificadores e indicadores de renováveis (vazamento).
COLUNAS_PROIBIDAS = {"pais", "ano", "lat", "lon", "renov_final", "renov_primaria", "baixo_carbono_pct",
                     "eletr_renov", "cap_renov_per_capita", "fluxo_financeiro"}

# Tolerância entre as métricas recalculadas aqui e as gravadas pelo notebook no metadata.json.
TOLERANCIA_METADATA = 0.01


@pytest.fixture(scope="session")
def metadata():
    return json.loads(CAMINHO_METADATA.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def pipeline():
    return joblib.load(CAMINHO_PIPELINE)


@pytest.fixture(scope="session")
def holdout(metadata):
    dados = pd.read_csv(CAMINHO_HOLDOUT)
    return dados[metadata["colunas_entrada"]], dados[ALVO]


@pytest.fixture(scope="session")
def classes_previstas(pipeline, holdout):
    X, _ = holdout
    return pipeline.predict(X)


# --- (a) Os arquivos carregam --------------------------------------------------------------------------
def test_arquivos_do_modelo_carregam(pipeline, metadata):
    assert hasattr(pipeline, "predict") and hasattr(pipeline, "predict_proba")
    assert metadata["colunas_entrada"], "O metadata.json não lista as colunas de entrada."


def test_versao_do_scikit_learn_confere_com_o_treino(metadata):
    assert sklearn.__version__ == metadata["versao_scikit_learn"], (
        f"scikit-learn {sklearn.__version__} instalado, mas o modelo foi treinado com "
        f"{metadata['versao_scikit_learn']}. O arquivo joblib pode não ser compatível.")


# --- (b) Formato da saída ------------------------------------------------------------------------------
def test_holdout_tem_as_colunas_esperadas(metadata):
    colunas = list(pd.read_csv(CAMINHO_HOLDOUT, nrows=0).columns)
    assert colunas == metadata["colunas_entrada"] + [ALVO]


def test_previsoes_de_classe_tem_o_formato_esperado(classes_previstas, holdout):
    X, _ = holdout
    assert classes_previstas.shape == (len(X),)
    assert set(np.unique(classes_previstas)) <= {0, 1}


def test_probabilidades_tem_o_formato_esperado(pipeline, holdout):
    X, _ = holdout
    probabilidades = pipeline.predict_proba(X)
    assert probabilidades.shape == (len(X), 2)
    assert ((probabilidades >= 0) & (probabilidades <= 1)).all()
    assert np.allclose(probabilidades.sum(axis=1), 1.0)


# --- (d) Só o holdout nunca visto no ajuste ------------------------------------------------------------
def test_holdout_nao_tem_colunas_de_vazamento():
    colunas = set(pd.read_csv(CAMINHO_HOLDOUT, nrows=0).columns)
    assert not colunas & COLUNAS_PROIBIDAS, f"Colunas proibidas no holdout: {sorted(colunas & COLUNAS_PROIBIDAS)}"


def test_holdout_tem_o_tamanho_e_a_proporcao_esperados(holdout):
    _, y = holdout
    assert len(y) == LINHAS_ESPERADAS_HOLDOUT
    assert y.mean() == pytest.approx(PROPORCAO_POSITIVOS_ESPERADA, abs=TOLERANCIA_PROPORCAO)


# --- (c) Desempenho mínimo -----------------------------------------------------------------------------
def test_recall_da_classe_positiva_atinge_o_minimo(classes_previstas, holdout):
    _, y = holdout
    recall = recall_score(y, classes_previstas)
    assert recall >= RECALL_MINIMO, f"Recall {recall:.3f} abaixo do mínimo de {RECALL_MINIMO}."


def test_f1_da_classe_positiva_atinge_o_minimo(classes_previstas, holdout):
    _, y = holdout
    f1 = f1_score(y, classes_previstas, zero_division=0)
    assert f1 >= F1_MINIMO, f"F1 {f1:.3f} abaixo do mínimo de {F1_MINIMO}."


# --- (e) Consistência com o metadata.json --------------------------------------------------------------
def test_metricas_conferem_com_as_gravadas_no_metadata(classes_previstas, holdout, metadata):
    _, y = holdout
    gravadas = metadata["metricas_holdout"]
    assert recall_score(y, classes_previstas) == pytest.approx(gravadas["recall"], abs=TOLERANCIA_METADATA)
    assert f1_score(y, classes_previstas, zero_division=0) == pytest.approx(gravadas["f1"], abs=TOLERANCIA_METADATA)
