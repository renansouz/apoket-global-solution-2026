# APOKET — Relatório ML v2

Experimento: C

Algoritmo: KMeans

Parâmetro: 2

Status: candidato_pendente_revisao_humana

Métricas:

```json
{
  "silhouette": 0.38366932304018314,
  "estabilidade_ari": 0.9666653200340998,
  "davies_bouldin": 1.0164982804028388,
  "calinski_harabasz": 76.1777807276357,
  "menor_grupo": 45,
  "maior_grupo_pct": 53.125,
  "pct_ruido": 0.0
}
```

## Perfil dos grupos

```text
 cluster  distritos  populacao_mediana  renda_mediana  ipvs_mediana  oferta_mediana
       0         45           149700.0        2819.71         28.56      210.877511
       1         51            80880.0        6566.57          2.30      665.141007
```

## Interpretação

O modelo descreve semelhanças territoriais. Não foi treinado para prever demanda ou lucro. A seleção considera equilíbrio e estabilidade além das métricas internas.

## Sensibilidade

Comparar os experimentos D_bruto, D_log e D_confianca no CSV de experimentos.
