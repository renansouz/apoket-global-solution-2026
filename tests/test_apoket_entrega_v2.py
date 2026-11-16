import os
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(
    0,
    str(ROOT / "src/citizentech/ml"),
)

try:
    import apoket_ml_v2 as ml
except ImportError:
    import apoket_entrega_v2 as ml


def test_normalizacao_distrito():
    assert ml.normalizar("São Rafael") == "sao rafael"
    assert ml.normalizar(" CIDADE TIRADENTES ") == "cidade tiradentes"


def test_integridade_96_distritos():
    df = ml.preparar_dados()
    assert len(df) == 96
    assert df.cd_dist.nunique() == 96
    assert np.isfinite(
        df.oferta_10mil.to_numpy()
    ).all()


def test_rejeitar_agrupamento_93_3():
    metricas = {
        "silhouette": 0.7682,
        "estabilidade_ari": 0.8716,
        "menor_grupo": 3,
        "pct_ruido": 0.0,
    }

    assert not ml.criterio_grupos(
        metricas,
        maior_grupo_pct=100 * 93 / 96,
    )


def test_consulta_por_nome():
    resultado = ml.recomendar(
        "taxonomia",
        "gym",
        distrito="Cidade Tiradentes",
        salvar=False,
    )

    assert len(resultado["resultados"]) == 1

    item = resultado["resultados"][0]

    assert item["distrito"] == "Cidade Tiradentes"
    assert 0 <= item["score_triagem_0_100"] <= 100


def test_categoria_invalida():
    with pytest.raises(ValueError):
        ml.recomendar(
            "taxonomia",
            "categoria_inexistente_123",
            salvar=False,
        )


@pytest.mark.skipif(
    os.getenv("APOKET_TEST_POSTGIS") != "1",
    reason="Teste espacial opcional; requer Docker/PostGIS",
)
def test_competitividade_postgis():
    resultado = ml.concorrencia(
        -23.5505, -46.6333,
        "taxonomia", "gym",
    )

    assert (
        0 <= resultado["pontos_500m"]
        <= resultado["pontos_1000m"]
        <= resultado["pontos_2000m"]
    )

    assert (
        resultado["pontos_1000m_confianca_alta"]
        <= resultado["pontos_1000m"]
    )
