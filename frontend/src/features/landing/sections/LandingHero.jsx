import { Link } from 'react-router-dom';
import Button from '../../../shared/ui/Button.jsx';
import lupaGreeting from '../../../assets/landing/lupa/lupa-greeting.webp';
import { MAP_DISTRICTS, MAP_POINTS, MAP_VIEWBOX } from '../data/landingMap.js';

const BORDERS = MAP_DISTRICTS.map((district) => district.d).join('');
const LINE = connectionPath(MAP_POINTS.origin, MAP_POINTS.need);

/** Curva suave entre os dois pontos (quadrática, com leve arqueamento perpendicular). */
export function connectionPath(a, b) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const cx = (a.x + b.x) / 2 - dy * 0.22;
  const cy = (a.y + b.y) / 2 + dx * 0.22;
  return `M${a.x} ${a.y}Q${cx.toFixed(1)} ${cy.toFixed(1)} ${b.x} ${b.y}`;
}

const MAP_LABEL =
  'Mapa estilizado dos 96 distritos do município de São Paulo, com dois pontos separados e uma linha que começa a ligar um ao outro.';

export default function LandingHero() {
  const { origin, need } = MAP_POINTS;

  return (
    <section className="lp-hero lp-stage" aria-labelledby="lp-hero-title">
      <div className="lp-hero__inner">
        <div className="lp-hero__copy">
          <p className="lp-eyebrow lp-rise" style={{ '--i': 0 }}>
            Onde abrir. Onde falta. Onde importa.
          </p>

          <h1 id="lp-hero-title" className="lp-hero__title">
            <span className="lp-hero__line lp-rise" style={{ '--i': 1 }}>
              Uma cidade inteira.{' '}
            </span>
            <span className="lp-hero__line lp-rise" style={{ '--i': 2 }}>
              Milhares de possibilidades.{' '}
            </span>
            <span className="lp-hero__line lp-rise" style={{ '--i': 3 }}>
              Mas <em className="lp-onde">onde</em> começar?
            </span>
          </h1>

          <p className="lp-hero__lead lp-rise" style={{ '--i': 4 }}>
            O APOKET transforma dados territoriais em inteligência para compreender onde os negócios podem fazer
            sentido e onde os serviços fazem falta.
          </p>

          <div className="lp-hero__actions lp-rise" style={{ '--i': 5 }}>
            <Button as={Link} to="/workspace">
              Quero empreender
            </Button>
            <Button as={Link} to="/workspace?view=map" variant="secondary">
              Quero explorar meu território
            </Button>
          </div>
        </div>

        <div className="lp-hero__visual">
          <svg
            className="lp-map"
            viewBox={`0 0 ${MAP_VIEWBOX.width} ${MAP_VIEWBOX.height}`}
            style={{ aspectRatio: `${MAP_VIEWBOX.width} / ${MAP_VIEWBOX.height}` }}
            role="img"
            aria-label={MAP_LABEL}
          >
            <path className="lp-map__borders" d={BORDERS} />
            <path className="lp-map__ghost" d={LINE} />
            <path className="lp-map__line" d={LINE} pathLength="1" />

            <g transform={`translate(${origin.x} ${origin.y})`}>
              <g className="lp-map__point lp-map__point--origin">
                <circle className="lp-map__pulse" r="8" />
                <circle className="lp-map__dot" r="8" />
              </g>
            </g>
            <g transform={`translate(${need.x} ${need.y})`}>
              <g className="lp-map__point lp-map__point--need">
                <circle className="lp-map__pulse" r="8" />
                <circle className="lp-map__dot" r="8" />
              </g>
            </g>
          </svg>

          <img
            className="lp-hero__lupa lp-rise"
            style={{ '--i': 6 }}
            src={lupaGreeting}
            width="640"
            height="640"
            alt=""
            draggable={false}
          />

          <ul className="lp-legend" aria-label="Legenda do mapa">
            <li>
              <span className="lp-legend__dot lp-legend__dot--origin" aria-hidden="true" />
              Quem quer abrir um negócio
            </li>
            <li>
              <span className="lp-legend__dot lp-legend__dot--need" aria-hidden="true" />
              Quem sente falta de um serviço
            </li>
            <li>
              <span className="lp-legend__line" aria-hidden="true" />A informação que aproxima os dois
            </li>
          </ul>
          <p className="lp-hero__caption">Município de São Paulo · 96 distritos</p>
        </div>
      </div>
    </section>
  );
}