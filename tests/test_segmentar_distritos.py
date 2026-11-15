"""Testes sintéticos da segmentação K-Means (sem banco e sem dados reais)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "citizentech" / "analytics"))
import segmentar_distritos as s  # noqa: E402


def _df(**over):
    base = {
        "cd_dist": ["1", "2", "3", "4"], "nm_dist": list("ABCD"),
        "populacao": [1000, 0, 2000, 3000], "domicilios": [400, 10, 800, 1200],
        "renda_media_responsavel": [3000.0, 2000.0, None, 5000.0],
        "pct_ipvs_alta_muito_alta": [10.0, 20.0, 30.0, 40.0],
        "area_km2": [2.0, 3.0, 4.0, 5.0],
    }
    base.update(over)
    return pd.DataFrame(base)


def test_distrito_com_dado_ausente_fica_fora_e_nada_e_imputado():
    feats, usadas, completo = s.build_features(_df())
    assert usadas == s.FEATURES
    # linha 2: população 0 -> log indefinido; linha 3: renda ausente. Nenhuma das duas é preenchida.
    assert completo.tolist() == [True, False, False, True]
    assert pd.isna(feats.loc[1, "log_populacao"])   # população 0 NÃO vira log(0) nem 0
    assert pd.isna(feats.loc[2, "log_renda"])       # renda ausente NÃO vira 0


def test_sem_area_a_densidade_e_descartada_sem_derrubar_o_resto():
    feats, usadas, completo = s.build_features(_df(
        populacao=[1000, 1500, 2000, 3000], renda_media_responsavel=[3000.0, 2000.0, 4000.0, 5000.0],
        area_km2=[None, None, None, None]))
    assert "log_densidade" not in usadas
    assert completo.all()


def test_densidade_e_pessoas_por_domicilio_sao_calculadas_corretamente():
    feats, _, _ = s.build_features(_df(
        populacao=[1000, 1500, 2000, 3000], renda_media_responsavel=[3000.0, 2000.0, 4000.0, 5000.0]))
    assert feats.loc[0, "hab_por_domicilio"] == 1000 / 400
    assert np.isclose(feats.loc[0, "log_densidade"], np.log(1000 / 2.0))


def test_dois_blocos_bem_separados_resultam_em_k2_estavel():
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(0, 0.3, (20, 5)), rng.normal(6, 0.3, (20, 5))])
    table, best, km = s.segment(X, range(2, 6))
    assert best == 2
    linha = table[table["k"] == 2].iloc[0]
    assert linha["menor_grupo"] == 20
    assert linha["silhouette"] > 0.8
    assert linha["estabilidade_ari"] > 0.9
    assert sorted(np.bincount(km.labels_)) == [20, 20]


def test_outlier_isolado_aparece_como_grupo_de_tamanho_1():
    """É exatamente o sinal que o main usa para tratar um distrito como atípico (ex.: Marsilac)."""
    rng = np.random.default_rng(1)
    X = np.vstack([rng.normal(0, 0.3, (25, 5)), rng.normal(5, 0.3, (25, 5)), np.full((1, 5), 40.0)])
    _, _, km = s.segment(X, s.KS)
    tamanhos = np.bincount(km.labels_)
    assert (tamanhos < s.MIN_GROUP).any()
