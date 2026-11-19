import { Link } from 'react-router-dom';
import '../../shared/ui/Editorial.css';

const SOURCES = [
  ['População e domicílios', 'IBGE, Censo 2022'],
  ['Renda do responsável', 'IBGE, Censo 2022'],
  ['Vulnerabilidade social', 'Índice Paulista de Vulnerabilidade Social (IPVS)'],
  ['Pontos comerciais mapeados', 'Overture Maps'],
  ['Estabelecimentos e empregos formais', 'ObservaSampa (séries até 2021)'],
];

const METRICS = [
  ['Distritos agrupados', '96'],
  ['Algoritmo', 'K-Means, experimento C, K = 2, semente 42'],
  ['Silhouette', '0,384'],
  ['Estabilidade (ARI)', '0,967'],
  ['Davies-Bouldin', '1,016'],
  ['Calinski-Harabasz', '76,2'],
  ['Menor grupo', '45 distritos'],
  ['Maior grupo', '53,1% dos distritos (51)'],
];

export default function MethodologyPage() {
  return (
    <article className="edit">
      <header className="edit__head">
        <h1>Metodologia</h1>
        <p className="edit__lead">
          Como o APOKET transforma dados públicos em perguntas para investigar. O objetivo é orientar uma investigação
          territorial, não prever resultado comercial.
        </p>
      </header>

      <section className="edit__section" aria-labelledby="m-flow">
        <h2 id="m-flow">Do dado à resposta</h2>
        <ol className="edit__flow">
          <li>
            <strong>Fontes públicas</strong>
            <span>Censo, IPVS, Overture Maps e ObservaSampa, reunidos por distrito.</span>
          </li>
          <li>
            <strong>Engenharia de dados</strong>
            <span>Os 96 distritos de São Paulo viram uma base única, com código oficial de nove dígitos.</span>
          </li>
          <li>
            <strong>Machine Learning</strong>
            <span>Um score de triagem por categoria e um agrupamento exploratório de distritos.</span>
          </li>
          <li>
            <strong>Lupa</strong>
            <span>Consulta a base e o modelo e redige a resposta com um modelo de linguagem.</span>
          </li>
          <li>
            <strong>Você</strong>
            <span>Confere os dados estruturados no mapa e na ficha, e decide o que investigar em campo.</span>
          </li>
        </ol>
      </section>

      <section className="edit__section" aria-labelledby="m-sources">
        <h2 id="m-sources">Fontes e unidade territorial</h2>
        <p>
          A unidade de análise é o distrito administrativo do município de São Paulo. São 96 distritos, identificados pelo
          código oficial de nove dígitos.
        </p>
        <div className="edit__table-wrap">
          <table className="edit__table">
            <thead>
              <tr>
                <th scope="col">Indicador</th>
                <th scope="col">Fonte</th>
              </tr>
            </thead>
            <tbody>
              {SOURCES.map(([name, source]) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>{source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="edit__callout">
          As fontes têm datas diferentes. Os indicadores econômicos chegam até 2021, e os dados do IBGE e do Overture
          têm referências distintas. Compare com cuidado.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="m-score">
        <h2 id="m-score">Score de triagem</h2>
        <p>
          O score indica a <strong>prioridade de investigação territorial</strong> de um distrito para uma categoria.
          Ele combina duas dimensões observadas: a lacuna de oferta mapeada e o porte da população.
        </p>
        <ul>
          <li>
            <strong>Lacuna relativa (peso 56,25%):</strong> compara os pontos mapeados por 10 mil habitantes do distrito
            com a taxa do município. Quanto menor a oferta mapeada, maior a lacuna.
          </li>
          <li>
            <strong>População relativa (peso 43,75%):</strong> posição do distrito entre os 96 por número de habitantes.
          </li>
        </ul>
        <p className="edit__callout">
          Não é probabilidade de lucro, de demanda ou de sucesso. A concorrência por raio não entra no cálculo. Um
          distrito sem nenhum ponto mapeado recebe a maior lacuna, o que não prova ausência de estabelecimentos.
        </p>
        <details className="edit__details">
          <summary>Detalhes técnicos do score</summary>
          <div className="edit__details-body">
            <p className="edit__code">score = 100 × (0,5625 × lacuna + 0,4375 × população_relativa)</p>
            <p>
              Os pesos originais da proposta (45 e 35) foram renormalizados para 56,25% e 43,75%, porque o terceiro
              fator da proposta, a concorrência local, ainda não é estimado. O score é calculado no módulo de ML e o
              frontend apenas exibe o valor exportado, sem recalcular.
            </p>
          </div>
        </details>
      </section>

      <section className="edit__section" aria-labelledby="m-cluster">
        <h2 id="m-cluster">Grupos de distritos (exploratório)</h2>
        <p>
          Um agrupamento K-Means separa os distritos em dois grupos por semelhança de perfil: população, renda,
          vulnerabilidade social e peso do comércio no emprego formal.
        </p>
        <p className="edit__callout">
          O modelo é um <strong>candidato pendente de revisão humana</strong>. Os grupos descrevem semelhanças
          estatísticas e não indicam distritos melhores ou piores. Por isso o agrupamento ainda não aparece como camada no
          mapa.
        </p>
        <details className="edit__details">
          <summary>Métricas e configuração do modelo</summary>
          <div className="edit__details-body">
            <div className="edit__table-wrap">
              <table className="edit__table">
                <tbody>
                  {METRICS.map(([name, value]) => (
                    <tr key={name}>
                      <th scope="row">{name}</th>
                      <td>{value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Variáveis usadas: população e renda em escala logarítmica, percentual de população em vulnerabilidade
              alta ou muito alta (IPVS) e participação do emprego no comércio.
            </p>
          </div>
        </details>
      </section>

      <section className="edit__section" aria-labelledby="m-limits">
        <h2 id="m-limits">Limitações</h2>
        <ul>
          <li>Pontos mapeados não equivalem a estabelecimentos em funcionamento.</li>
          <li>Zero pontos mapeados não prova ausência de concorrência.</li>
          <li>Não há dados de faturamento nesta base.</li>
          <li>Indicadores econômicos chegam até 2021.</li>
          <li>O texto da Lupa é redigido por um modelo de linguagem. Em caso de divergência, vale o dado estruturado.</li>
        </ul>
        <p>
          Veja também a <Link to="/privacidade">política de privacidade</Link> e o <Link to="/workspace">workspace</Link>.
        </p>
      </section>
    </article>
  );
}
