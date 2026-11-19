import { z } from 'zod';
import { ApiError } from '../../../shared/api/http.js';
import { isValidSessionId } from '../state/session.js';

/* ---------- helpers ---------- */

const numLike = z.union([z.number(), z.string()]);

/** A API manda alguns números como string. null/vazio continua null (nunca vira 0). */
function toNumber(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === 'string' && value.trim() === '') return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

function hasValue(v) {
  return v !== null && v !== undefined && v !== false && v !== '';
}

const nullableString = z.string().nullish().transform((v) => v ?? null);
const nullableNumber = numLike.nullish().transform(toNumber);
const nullableBoolean = z.boolean().nullish().transform((v) => v ?? null);
const districtCode = numLike.transform((v) => String(v).trim());
const list = (schema) =>
  z
    .array(schema)
    .nullish()
    .transform((v) => v ?? []);

const KIND_BY_TIPO = {
  observado: 'observed',
  calculado: 'calculated',
  estimativa_modelo: 'model_estimate',
};

export function indicatorKind(tipo) {
  return typeof tipo === 'string' && Object.hasOwn(KIND_BY_TIPO, tipo) ? KIND_BY_TIPO[tipo] : 'unknown';
}

/* ---------- schemas internos (snake_case da API -> camelCase da UI) ---------- */

const IndicatorSchema = z
  .object({
    nome: z.string(),
    valor: numLike.nullish().transform((v) => (v == null ? null : String(v))),
    unidade: nullableString,
    periodo: nullableString,
    tipo: nullableString,
  })
  .transform((i) => ({
    name: i.nome,
    value: i.valor,
    valueNumber: toNumber(i.valor),
    unit: i.unidade,
    period: i.periodo,
    kind: indicatorKind(i.tipo),
  }));

const HighlightSchema = z
  .object({ titulo: z.string(), detalhe: nullableString })
  .transform((h) => ({ title: h.titulo, detail: h.detalhe }));

const CategorySchema = z
  .object({ chave: z.string(), nivel: nullableString, rotulo: nullableString })
  .transform((c) => ({ key: c.chave, level: c.nivel, label: c.rotulo }));

const RecommendationSchema = z
  .object({
    distrito_nome: z.string(),
    distrito_cd: districtCode.refine((v) => /^\d{1,12}$/.test(v), 'código distrital inválido'),
    zona: nullableString,
    prioridade_descentralizacao: nullableBoolean,
    zona_confere: nullableBoolean,
    categoria: CategorySchema.nullish().transform((v) => v ?? null),
    cluster: nullableNumber,
    destaques: list(HighlightSchema),
    indicadores: list(IndicatorSchema),
  })
  .transform((r) => ({
    districtCode: r.distrito_cd,
    districtName: r.distrito_nome,
    zone: r.zona,
    decentralizationPriority: r.prioridade_descentralizacao,
    zoneMatches: r.zona_confere,
    category: r.categoria,
    cluster: r.cluster,
    highlights: r.destaques,
    indicators: r.indicadores,
  }));

const AlternativeSchema = z
  .object({
    distrito_nome: z.string(),
    distrito_cd: districtCode,
    zona: nullableString,
    motivo: nullableString,
  })
  .transform((a) => ({
    districtCode: a.distrito_cd,
    districtName: a.distrito_nome,
    zone: a.zona,
    reason: a.motivo,
  }));

/** `finalScore` é a ordenação interna do backend (inclui bônus). NÃO é o score do ML v2. */
const RankingItemSchema = z
  .object({
    nome: z.string(),
    cd: districtCode,
    zona: nullableString,
    score: nullableNumber,
    final: nullableNumber,
    pontos: nullableNumber,
    por10mil: nullableNumber,
  })
  .transform((r) => ({
    districtCode: r.cd,
    districtName: r.nome,
    zone: r.zona,
    triageScore: r.score,
    finalScore: r.final,
    points: r.pontos,
    per10k: r.por10mil,
  }));

const SourceSchema = z
  .object({ nome: z.string(), referencia: nullableString, periodo: nullableString })
  .transform((s) => ({ name: s.nome, reference: s.referencia, period: s.periodo }));

const SlotsSchema = z
  .object({
    categoria: nullableString,
    regiao: nullableString,
    valor_investimento: nullableNumber,
  })
  .transform((s) => ({ category: s.categoria, region: s.regiao, investment: s.valor_investimento }));

const MetaSchema = z
  .object({
    intencao: nullableString,
    texto_gerado_por: nullableString,
    llm_erro: z.unknown().optional(),
    erro: z.unknown().optional(),
    tempo_ms: nullableNumber,
    modelo: nullableString,
    tokens_total: nullableNumber,
  })
  .transform((m) => ({
    intent: m.intencao,
    textSource:
      m.texto_gerado_por === 'llm' ? 'llm' : m.texto_gerado_por === 'modelo_pronto' ? 'template' : 'unknown',
    llmFailed: hasValue(m.llm_erro), // não expomos o texto técnico do erro
    hasError: hasValue(m.erro),
    elapsedMs: m.tempo_ms,
    model: m.modelo,
    tokensTotal: m.tokens_total,
  }));

const EMPTY_META = {
  intent: null,
  textSource: 'unknown',
  llmFailed: false,
  hasError: false,
  elapsedMs: null,
  model: null,
  tokensTotal: null,
};
const EMPTY_SLOTS = { category: null, region: null, investment: null };

/** Só o essencial é obrigatório. O resto é tolerante: o que falhar vira fallback + aviso em `issues`. */
const ResponseSchema = z.object({
  session_id: z.string().nullish(),
  pergunta: z.string().nullish(),
  resposta_texto: z.string().trim().min(1),
  recomendacao: z.unknown().optional(),
  alternativas: z.unknown().optional(),
  ranking: z.unknown().optional(),
  perguntas_de_acompanhamento: z.unknown().optional(),
  fontes: z.unknown().optional(),
  slots: z.unknown().optional(),
  metadados: z.unknown().optional(),
});

const AlternativesSchema = z.array(AlternativeSchema);
const RankingSchema = z.array(RankingItemSchema);
const SourcesSchema = z.array(SourceSchema);
const FollowUpsSchema = z.array(z.string());

function soft(schema, value, fallback, label, issues) {
  if (value === null || value === undefined) return fallback;
  const result = schema.safeParse(value);
  if (result.success) return result.data;
  issues.push(label);
  return fallback;
}

/**
 * Valida e normaliza a resposta de POST /api/lupa/chat.
 * Lança ApiError('invalid_response') se faltar o essencial (texto da resposta).
 */
export function parseLupaResponse(raw) {
  const top = ResponseSchema.safeParse(raw);
  if (!top.success) {
    throw new ApiError('invalid_response', 'A Lupa respondeu em um formato inesperado.');
  }
  const d = top.data;
  const issues = [];

  return {
    sessionId: isValidSessionId(d.session_id) ? d.session_id : null,
    question: d.pergunta ?? null,
    text: d.resposta_texto,
    recommendation: soft(RecommendationSchema, d.recomendacao, null, 'recomendacao', issues),
    alternatives: soft(AlternativesSchema, d.alternativas, [], 'alternativas', issues),
    ranking: soft(RankingSchema, d.ranking, [], 'ranking', issues),
    followUps: soft(FollowUpsSchema, d.perguntas_de_acompanhamento, [], 'perguntas_de_acompanhamento', issues)
      .map((s) => s.trim())
      .filter(Boolean),
    sources: soft(SourcesSchema, d.fontes, [], 'fontes', issues),
    slots: soft(SlotsSchema, d.slots, EMPTY_SLOTS, 'slots', issues),
    meta: soft(MetaSchema, d.metadados, EMPTY_META, 'metadados', issues),
    issues,
  };
}
