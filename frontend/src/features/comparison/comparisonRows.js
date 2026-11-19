import { resolveCategory } from '../territory/data/mapLayers.js';
import { CATEGORY_LABELS, pickOferta } from '../territory/data/territoryData.js';

const INT = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 });
const ONE = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
const TWO = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const BRL = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });

/** Formata só para exibição. Ausente continua ausente (null), nunca vira 0. */
export function fmt(value, formatter) {
  return typeof value === 'number' && Number.isFinite(value) ? formatter.format(value) : null;
}

export function validPosition(position, total) {
  return Number.isFinite(position) && Number.isFinite(total) && total > 1 && position >= 1 && position <= total
    ? position
    : null;
}

function offerEntry(district, category) {
  return category ? (pickOferta(district, category)?.entry ?? null) : null;
}

function scoreEntry(index, district, category) {
  return category ? (index.mlScores?.categorias?.[category]?.scores?.[district.cd_dist] ?? null) : null;
}

/**
 * Monta as linhas da comparação a partir dos valores JÁ exportados.
 * Nada é calculado aqui: posições e scores vêm prontos da exportação.
 */
export function buildRows(index, a, b, category) {
  const catalog = new Map((index.meta?.catalogo_indicadores ?? []).map((item) => [item.chave, item]));
  const info = (key) => catalog.get(key) ?? {};

  const rows = [
    {
      key: 'populacao',
      label: info('populacao').rotulo ?? 'População',
      a: fmt(a.populacao, INT),
      b: fmt(b.populacao, INT),
      unit: info('populacao').unidade,
      source: info('populacao').fonte,
    },
    {
      key: 'domicilios',
      label: info('domicilios').rotulo ?? 'Domicílios',
      a: fmt(a.domicilios, INT),
      b: fmt(b.domicilios, INT),
      unit: info('domicilios').unidade,
      source: info('domicilios').fonte,
    },
    {
      key: 'renda',
      label: info('renda_media_responsavel').rotulo ?? 'Rendimento médio do responsável',
      a: fmt(a.renda_media_responsavel, BRL),
      b: fmt(b.renda_media_responsavel, BRL),
      unit: 'por mês',
      source: info('renda_media_responsavel').fonte,
    },
    {
      key: 'ipvs',
      label: 'População em vulnerabilidade alta ou muito alta (IPVS)',
      a: fmt(a.ipvs?.pct_alta_muito_alta, ONE),
      b: fmt(b.ipvs?.pct_alta_muito_alta, ONE),
      unit: '% da população',
      source: info('ipvs.pct_alta_muito_alta').fonte,
    },
  ];

  const resolved = resolveCategory(index, category);
  if (resolved) {
    const label = (CATEGORY_LABELS[resolved] ?? resolved).toLowerCase();
    const offerA = offerEntry(a, resolved);
    const offerB = offerEntry(b, resolved);
    const total = offerA?.total_com_dado ?? offerB?.total_com_dado ?? null;

    rows.push({
      key: 'pontos',
      label: `Pontos mapeados de ${label}`,
      a: fmt(offerA?.pontos_mapeados, INT),
      b: fmt(offerB?.pontos_mapeados, INT),
      unit: 'pontos',
      source: info('comercial.pontos_mapeados').fonte,
    });
    rows.push({
      key: 'oferta',
      label: `Pontos de ${label} por 10 mil habitantes`,
      a: fmt(offerA?.por_10mil, TWO),
      b: fmt(offerB?.por_10mil, TWO),
      unit: info('oferta.por_10mil').unidade,
      source: info('oferta.por_10mil').fonte,
      position: {
        a: validPosition(offerA?.posicao_por_10mil_crescente, total),
        b: validPosition(offerB?.posicao_por_10mil_crescente, total),
        total,
        left: 'Menor oferta',
        right: 'Maior oferta',
      },
    });

    if (index.mlScores) {
      const scoreA = scoreEntry(index, a, resolved);
      const scoreB = scoreEntry(index, b, resolved);
      const scoreTotal = index.mlScores?.meta?.distritos ?? 96;
      rows.push({
        key: 'score',
        label: `Score de triagem (${CATEGORY_LABELS[resolved] ?? resolved})`,
        a: fmt(scoreA?.score, ONE),
        b: fmt(scoreB?.score, ONE),
        unit: 'de 100',
        source: 'ML v2, prioridade de investigação',
        position: {
          a: validPosition(scoreA?.posicao_score_decrescente, scoreTotal),
          b: validPosition(scoreB?.posicao_score_decrescente, scoreTotal),
          total: scoreTotal,
          left: 'Maior prioridade',
          right: 'Menor prioridade',
        },
      });
    }
  }

  return rows;
}
