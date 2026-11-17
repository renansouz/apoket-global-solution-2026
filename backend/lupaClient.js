// Cliente da Lupa para o front (React/Vite). Copie para frontend/src/services/lupaClient.js
const API = import.meta.env?.VITE_LUPA_API ?? "http://localhost:8000";
const KEY = "apoket_lupa_session";

export const getSessionId = () => localStorage.getItem(KEY) || null;
export async function listarCategorias(q = "") {
  const res = await fetch(`${API}/api/lupa/categorias?q=${encodeURIComponent(q)}`);
  return res.ok ? res.json() : []; // [{chave, nivel, rotulo, total_pontos}]
}
export const newSession = () => localStorage.removeItem(KEY);

/**
 * @param {string} mensagem
 * @param {{categoria?:string, regiao_desejada?:string, valor_investimento?:number,
 *          contexto?:{distrito_cd?:string, latitude?:number, longitude?:number}}} [opcoes]
 *   regiao_desejada: "zona leste" | "Itaquera" | "sem preferência"
 * @returns {Promise<{
 *   resposta_texto:string,
 *   recomendacao:null|{distrito_nome:string, distrito_cd?:string, zona:string, cluster?:number,
 *     latitude?:number, longitude?:number, prioridade_descentralizacao:boolean, zona_confere:boolean,
 *     destaques:{titulo:string,detalhe:string}[],
 *     indicadores:{nome:string,valor?:string,unidade?:string,periodo?:string,tipo:string}[]},
 *   alternativas:{distrito_nome:string,motivo:string}[],
 *   ranking:{nome:string,cd:string,zona:string,score:number,final:number,pontos:number,por10mil:number}[],
 *   slots:{categoria:string,regiao:string,valor_investimento:number|null},
 *   metadados:{chamadas_llm:number,tokens_total:number,texto_gerado_por:string,tempo_ms:number},
 *   perguntas_de_acompanhamento:string[],
 *   fontes:{nome:string,referencia?:string,periodo?:string}[],
 *   session_id:string, tempo_ms:number}>}
 */
export async function perguntarLupa(mensagem, opcoes = {}) {
  const res = await fetch(`${API}/api/lupa/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mensagem, session_id: getSessionId(), ...opcoes }),
  });
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}));
    throw new Error(typeof detail === "string" ? detail : `Erro ${res.status}`);
  }
  const data = await res.json();
  localStorage.setItem(KEY, data.session_id); // mantém o histórico entre mensagens
  return data;
}