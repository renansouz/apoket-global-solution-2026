import useInView from '../hooks/useInView.js';
import { MAP_DISTRICTS, MAP_POINTS, MAP_VIEWBOX } from '../data/landingMap.js';
import { connectionPath } from './LandingHero.jsx';
import '../styles/connection.css';

const { origin, need } = MAP_POINTS;
const LINE = connectionPath(origin, need);
const WAVE_MS = 1500;

/** Centro aproximado de um path "M x yL x y...Z" (média dos vértices). */
function centerOf(d) {
  const values = (d.match(/-?\d+(?:\.\d+)?/g) ?? []).map(Number);
  let sx = 0;
  let sy = 0;
  let n = 0;
  for (let i = 0; i + 1 < values.length; i += 2) {
    sx += values[i];
    sy += values[i + 1];
    n += 1;
  }
  return n ? { x: sx / n, y: sy / n } : origin;
}

// Os distritos surgem em onda, a partir do ponto de origem.
const DISTRICTS = (() => {
  const items = MAP_DISTRICTS.map(({ code, d }) => {
    const c = centerOf(d);
    return { code, d, dist: Math.hypot(c.x - origin.x, c.y - origin.y) };
  });
  const max = Math.max(...items.map((item) => item.dist)) || 1;
  return items.map((item) => ({ code: item.code, d: item.d, delay: Math.round((item.dist / max) * WAVE_MS) }));
})();

const MAP_LABEL =
  'Mapa estilizado dos 96 distritos de São Paulo. Os distritos surgem a partir de um ponto e uma linha completa a ligação entre os dois pontos.';

export default function LandingConnection() {
  const [mapRef, inView] = useInView({ threshold: 0.3 });

  return (
    <section className="lp-stage lp-conn" id="conexao" aria-labelledby="lp-conn-title" data-in={inView}>
      <div className="lp-conn__inner">
        <div className="lp-conn__copy">
          <p className="lp-eyebrow">A conexão</p>
          <h2 id="lp-conn-title" className="lp-conn__title">
            Quando entendemos melhor o território, conseguimos enxergar{' '}
            <span className="lp-conn__accent">possibilidades que antes estavam escondidas nos dados.</span>
          </h2>
          <p className="lp-conn__text">
            São 96 distritos do município de São Paulo, vistos com a mesma régua: população, renda, vulnerabilidade
            social e oferta comercial mapeada.
          </p>
        </div>

        <div className="lp-conn__visual" ref={mapRef}>
          <svg
            className="lp-conn__map"
            viewBox={`0 0 ${MAP_VIEWBOX.width} ${MAP_VIEWBOX.height}`}
            style={{ aspectRatio: `${MAP_VIEWBOX.width} / ${MAP_VIEWBOX.height}` }}
            role="img"
            aria-label={MAP_LABEL}
          >
            {DISTRICTS.map((district) => (
              <path key={district.code} className="lp-conn__d" d={district.d} style={{ '--d': `${district.delay}ms` }} />
            ))}

            <path
              className="lp-conn__line"
              d={LINE}
              pathLength="1"
              style={{ '--line-delay': `${WAVE_MS - 300}ms` }}
            />

            <g transform={`translate(${origin.x} ${origin.y})`}>
              <g className="lp-conn__point lp-conn__point--origin">
                <circle className="lp-conn__dot" r="8" />
              </g>
            </g>
            <g transform={`translate(${need.x} ${need.y})`}>
              <g className="lp-conn__point lp-conn__point--need" style={{ '--point-delay': `${WAVE_MS + 1200}ms` }}>
                <circle className="lp-conn__dot" r="8" />
              </g>
            </g>
          </svg>
          <p className="lp-conn__note">Ilustração: os dois pontos são ilustrativos e não indicam distritos.</p>
        </div>
      </div>
    </section>
  );
}