# APOKET | Contrato e Dicionário de Machine Learning v2
**Versão:** 2.1.0 | **Data:** 17/11/2026

## 1. Score de Triagem Distrital (0 a 100)
- **Fórmula:** `score = 100 * (0.5625 * lacuna_relativa + 0.4375 * populacao_relativa)`
- **Interpretação:** Prioridade de investigação territorial, NUNCA probabilidade de lucro ou faturamento.

## 2. Tipos de Indicadores
- `observado`: Dados lidos diretamente das fontes oficiais (IBGE, Seade IPVS, Overture).
- `calculado`: Indicadores derivados por fórmula (ex.: Oferta local e Referência municipal por 10 mil habitantes).
- `estimativa_modelo`: Saídas estatísticas de clustering e scores de Machine Learning v2.
