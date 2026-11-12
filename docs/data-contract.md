# APOKET | Contrato de dados v0

**Status:** PROPOSTA, para validar com JV, Talles e Kevin · **Versão:** v0 · **Autor:** Renan · **Data:** 12/11/2026

> **Importante:** este contrato **especifica** o que a amostra v0 vai conter. A amostra **ainda não foi gerada**. Quando ela existir, este status muda para "gerado e testado".

---

## 1. Escopo (decisões que o contrato assume)

| Tema | Decisão | Estado |
|---|---|---|
| Território | Município de São Paulo inteiro (27.301 setores, 96 distritos), com **Mooca, Tatuapé e Itaquera** como distritos de demonstração | Proposto, aprovado por Renan, **a confirmar com o grupo** |
| Categoria principal | **Farmácia** (academia como segunda categoria) | Idem |
| Fonte dos indicadores | **Overture com confiança ≥ 0,75** como base; **OSM** como auditoria; cortes 0,50 e 0,90 como análise de sensibilidade | Idem |
| População e domicílios | IBGE, Censo 2022, agregados por setor, versão 20260520 | Decidido |
| Geometria | Malha de setores do IBGE (`SP_setores_CD2022.gpkg`, 2024) | Decidido |

Os cortes de confiança **não** são verdade científica: são uma análise de sensibilidade. Se a conclusão mudar muito entre 0,50 e 0,90, isso deve ser dito ao usuário.

---

## 2. Arquivos entregues

| Tabela | Granularidade | Onde |
|---|---|---|
| `setores_v0` | 1 linha por setor censitário | `data/sample/` (só os 3 distritos de demonstração) e `data/exports/` (município inteiro) |
| `distritos_v0` | 1 linha por distrito | idem |
| `estabelecimentos_v0` | 1 linha por estabelecimento e fonte | idem |
| `v0_metadata.json` | metadados da geração | `data/sample/` |

`data/exports/` **não vai para o Git**. O município inteiro será compartilhado pelo Drive do grupo.

**Formatos:** Parquet (preserva tipos) e CSV (UTF-8, separador `,`, ponto decimal, vazio = `NULL`). **Ao ler o CSV, trate `sector_code` e `district_code` como texto** (`dtype=str` no pandas), senão o Excel e o pandas podem perder zeros ou virar notação científica.

---

## 3. Tabela `setores_v0`

| Campo | Tipo | Significado | Nulo? |
|---|---|---|---|
| `sector_code` | texto (15 dígitos) | Código do setor censitário (chave) | Nunca |
| `district_code`, `district_name` | texto | Distrito (IBGE) | Nunca |
| `municipality_code` | texto | `3550308` | Nunca |
| `area_km2` | decimal | Área do setor | Não |
| `sector_type_code`, `situation_code` | texto | `CD_TIPO` e `CD_SIT` do IBGE (ex.: favela, unidade prisional, massa d'água) | Não |
| `population` | inteiro | Total de pessoas (`v0001`) | Não na v0 |
| `households` | inteiro | Total de domicílios (`v0002`) | Não na v0 |
| `rep_lon`, `rep_lat` | decimal | Ponto representativo do setor, **dentro** do polígono, em EPSG:4326 | Não |
| `pharmacy_count_osm` | inteiro | Farmácias no setor (OSM) | Não |
| `pharmacy_count_ov50`, `_ov75`, `_ov90` | inteiro | Farmácias no setor (Overture, confiança ≥ 0,50 / 0,75 / 0,90) | Não |
| `pharmacy_nearest_m_osm`, `_ov75` | decimal | Distância em **linha reta**, em metros, ao estabelecimento mais próximo | Só se não houver nenhum na área |
| `gym_*` | idem | Mesmos campos para academias | idem |
| `is_demo_district` | booleano | Mooca, Tatuapé ou Itaquera | Nunca |
| `is_simulated` | booleano | `false` em todas as linhas da v0 (dados reais) | Nunca |
| `data_source` | texto | Fontes e versões (ver metadados) | Nunca |
| `reference_year` | inteiro | `2022` (ano do Censo) | Nunca |

**Contagens por setor são pequenas e instáveis** (um setor tem em média poucas centenas de pessoas). Para comparar territórios, use o nível de distrito.

---

## 4. Tabela `distritos_v0`

`district_code`, `district_name`, `sectors`, `population`, `households`, `is_demo_district`, e para cada categoria: `*_count_osm`, `*_count_ov50`, `*_count_ov75`, `*_count_ov90` e `*_per_10k_osm`, `*_per_10k_ov50`, `*_per_10k_ov75`, `*_per_10k_ov90`.

`per_10k = contagem ÷ população × 10.000`. Fica **`NULL` se a população do distrito for 0**.

---

## 5. Tabela `estabelecimentos_v0`

| Campo | Significado |
|---|---|
| `source` | `osm` ou `overture` |
| `source_id` | OSM: `node/123`, `way/456`. Overture: identificador GERS |
| `category` | `pharmacy` ou `gym` |
| `name` | Nome comercial, como veio da fonte |
| `lon`, `lat` | EPSG:4326. Para prédios do OSM, é o **centro da caixa envolvente**, não necessariamente um ponto dentro do polígono |
| `confidence` | Só Overture (0 a 1). **`NULL` no OSM** |
| `sector_code`, `district_code` | `NULL` se o ponto estiver **fora** do município (margem de 5 km) |
| `in_municipality` | booleano |

---

## 6. Regras de leitura (obrigatórias)

1. **`NULL` não é zero.** `NULL` = não há informação. Um setor com 0 farmácias no OSM pode ser ausência real **ou** mapeamento incompleto.
2. **Distância é aproximação:** linha reta, entre o ponto representativo do setor e o estabelecimento, em EPSG:31983. **Não** é distância de caminhada e **não** representa onde cada morador vive.
3. **Estabelecimentos fora do município entram no cálculo da distância** (margem de 5 km), para setores na borda não ficarem distorcidos.
4. **OSM e Overture são fontes diferentes, não comparáveis uma-a-uma.** O Overture tem muito mais registros, 93% de uma única origem (Meta), e **não** informa se o local ainda funciona (`operating_status` vazio). O OSM tem cobertura desigual: em Itaquera quase não há registros, o que **parece sub-registro**.
5. **Não deduplicado.** A mesma farmácia pode aparecer duas vezes (nó e prédio no OSM, ou em mais de um provedor do Overture). A deduplicação é tarefa futura.
6. **Indicadores por habitante usam população residente.** Distritos comerciais podem parecer super-atendidos.

---

## 7. O que a v0 **não** tem

Renda (não carregada), feedbacks de moradores, distância de caminhada, população flutuante, estabelecimentos fechados, deduplicação, cobertura populacional por faixa de distância, custos de aluguel ou implantação (**nunca inventar**).

---

## 8. Para a Lupa (Kevin)

A Lupa deve receber **resultados prontos** (indicadores do distrito, fonte, corte de confiança, limitações), nunca as tabelas brutas. Frases como "deserto de farmácias" **não** são sustentadas por esses dados. Uma contagem baixa pode ser sub-registro.

---

## 9. Mudanças neste contrato

Qualquer renomeação, remoção ou mudança de tipo de campo é uma **mudança incompatível**: Renan avisa o grupo **antes**, e a versão passa para v1. Campos novos podem ser adicionados sem aviso.
