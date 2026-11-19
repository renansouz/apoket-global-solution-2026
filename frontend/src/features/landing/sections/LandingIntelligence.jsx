import useInView from '../hooks/useInView.js';

const STEPS = [
  { title: 'Dados territoriais', text: 'IBGE (Censo 2022), IPVS, ObservaSampa e Overture Maps.' },
  { title: 'Engenharia de dados', text: 'ETL em Python, padronização e integração espacial em PostgreSQL com PostGIS.' },
  { title: 'Análise e Machine Learning', text: 'K-Means agrupa os distritos em perfis exploratórios, e um score de triagem indica prioridade de investigação.' },
  { title: 'Lupa', text: 'Um agente (FastAPI e LangGraph) consulta esses dados e traduz o resultado em texto.' },
  { title: 'Experiência', text: 'Mapa dos 96 distritos, ficha territorial e conversa, no navegador.' },
];

export function LandingPipeline() {
  const [ref, inView] = useInView({ threshold: 0.3 });

  return (
    <section className="lp-pipe-section" id="como-funciona" aria-labelledby="lp-pipe-title">
      <div className="lp-section">
        <header className="lp-section__head">
          <p className="lp-eyebrow">Como a inteligência funciona</p>
          <h2 id="lp-pipe-title" className="lp-h2">
            Da base pública à resposta, em cinco etapas.
          </h2>
        </header>

        <ol ref={ref} className="lp-pipe" data-in={inView}>
          {STEPS.map((step, index) => (
            <li key={step.title} className="lp-pipe__step" style={{ '--n': index }}>
              <span className="lp-pipe__marker" aria-hidden="true" />
              <span className="lp-pipe__num">{String(index + 1).padStart(2, '0')}</span>
              <h3 className="lp-pipe__title">{step.title}</h3>
              <p className="lp-pipe__text">{step.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

const STATS = [
  { value: '96', label: 'distritos', source: 'Município de São Paulo' },
  { value: '27.301', label: 'setores censitários', source: 'IBGE, Censo 2022' },
  { value: '11.451.999', label: 'habitantes', source: 'IBGE, Censo 2022' },
  { value: '483.250', label: 'pontos comerciais mapeados', source: 'Overture Maps. Destes, 213.781 (cerca de 44%) têm confiança alta.' },
  { value: '2', label: 'perfis exploratórios de distritos', source: 'K-Means, Silhouette 0,3837. Agrupamento para comparar, não um ranking.' },
];

function Stat({ value, label, source }) {
  const [ref, inView] = useInView({ threshold: 0.4 });
  return (
    <div ref={ref} className="lp-reveal lp-stat" data-in={inView}>
      <p className="lp-stat__value">{value}</p>
      <div>
        <p className="lp-stat__label">{label}</p>
        <p className="lp-stat__source">{source}</p>
      </div>
    </div>
  );
}

export function LandingData() {
  return (
    <section className="lp-stage lp-data" id="dados" aria-labelledby="lp-data-title">
      <div className="lp-section">
        <header className="lp-section__head">
          <p className="lp-eyebrow">O que os dados revelam</p>
          <h2 id="lp-data-title" className="lp-h2">
            Uma base real de São Paulo, com a fonte de cada número.
          </h2>
        </header>
        <div className="lp-data__list">
          {STATS.map((stat) => (
            <Stat key={stat.label} {...stat} />
          ))}
        </div>
        <p className="lp-data__note">
          Pontos mapeados não são o total de estabelecimentos em funcionamento: a ausência de registro não prova a
          ausência do negócio em campo.
        </p>
      </div>
    </section>
  );
}

const LAYERS = [
  { tag: 'Observado', text: 'Dado lido de uma fonte oficial.', example: 'Pontos mapeados, população, renda.' },
  { tag: 'Calculado', text: 'Indicador derivado por fórmula.', example: 'Oferta local e referência municipal por 10 mil habitantes.' },
  { tag: 'Estimativa do modelo', text: 'Saída de clustering e de score de Machine Learning.', example: 'Perfil do distrito e prioridade de investigação.' },
  { tag: 'Texto da Lupa', text: 'Explicação escrita por um modelo de linguagem.', example: 'Em caso de divergência, vale o que está nos dados estruturados.' },
];

export function LandingTransparency() {
  const [ref, inView] = useInView({ threshold: 0.25 });

  return (
    <section className="lp-trans" id="transparencia" aria-labelledby="lp-trans-title">
      <div className="lp-section">
        <header className="lp-section__head">
          <p className="lp-eyebrow">Transparência</p>
          <h2 id="lp-trans-title" className="lp-h2">
            Cada número diz de onde veio.
          </h2>
          <p className="lp-lead">
            O APOKET mantém quatro camadas separadas, para que ninguém confunda um dado observado com uma estimativa ou
            com a interpretação de um modelo de linguagem.
          </p>
        </header>

        <ol ref={ref} className="lp-reveal lp-layers" data-in={inView}>
          {LAYERS.map((layer, index) => (
            <li key={layer.tag} className="lp-layer">
              <span className="lp-layer__num" aria-hidden="true">{index + 1}</span>
              <div>
                <h3 className="lp-layer__tag">{layer.tag}</h3>
                <p className="lp-layer__text">{layer.text}</p>
                <p className="lp-layer__example">{layer.example}</p>
              </div>
            </li>
          ))}
        </ol>

        <blockquote className="lp-caveat">
          O score indica <strong>prioridade de investigação territorial</strong>, não probabilidade de lucro.
        </blockquote>
      </div>
    </section>
  );
}