"""Gera um pipeline propositalmente ruim para provar que o teste de desempenho reprova modelos fracos.

O modelo é um DummyClassifier que sempre responde "renováveis baixas". Ele é salvo fora do repositório (pasta temporária),
para nunca ser confundido com o modelo real em model/.

Uso, a partir da raiz do repositório:
    python tests/gerar_modelo_dummy.py
Depois rode o pytest apontando para o arquivo gerado (o comando é impresso ao final).
"""
import json
import sys
import tempfile
from pathlib import Path

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier

RAIZ = Path(__file__).resolve().parent.parent
ALVO = "renovavel_alto"


def main():
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "modelo_dummy.joblib"

    metadata = json.loads((RAIZ / "model" / "metadata.json").read_text(encoding="utf-8"))
    dados = pd.read_csv(RAIZ / "model" / "test_set.csv")

    # O Dummy ignora as features: o ajuste só registra a classe mais frequente.
    modelo = DummyClassifier(strategy="most_frequent")
    modelo.fit(dados[metadata["colunas_entrada"]], dados[ALVO])
    joblib.dump(modelo, destino)

    print(f"Modelo dummy salvo em: {destino}")
    print("Para testá-lo:")
    print(f'  bash:        MODELO_PIPELINE="{destino}" pytest')
    print(f'  PowerShell:  $env:MODELO_PIPELINE="{destino}"; pytest')


if __name__ == "__main__":
    main()
