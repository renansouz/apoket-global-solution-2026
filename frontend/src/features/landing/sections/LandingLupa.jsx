import { useState } from 'react';
import { Link } from 'react-router-dom';
import Button from '../../../shared/ui/Button.jsx';
import useInView from '../hooks/useInView.js';
import greeting from '../../../assets/landing/lupa/lupa-greeting.webp';
import listening from '../../../assets/landing/lupa/lupa-listening.webp';
import thinking from '../../../assets/landing/lupa/lupa-thinking.webp';
import speaking from '../../../assets/landing/lupa/lupa-speaking.webp';
import success from '../../../assets/landing/lupa/lupa-success.webp';
import uncertain from '../../../assets/landing/lupa/lupa-uncertain.webp';
import capture from '../../../assets/landing/captures/mapa-ficha.webp';

const STATES = [
  { key: 'greeting', label: 'Boas-vindas', img: greeting, text: 'Você chega com uma dúvida sobre o território, sem precisar saber de onde vêm os dados.' },
  { key: 'listening', label: 'Escuta', img: listening, text: 'Você escreve o que quer entender. O distrito e a categoria que você escolhe viram contexto da pergunta.' },
  { key: 'thinking', label: 'Pensamento', img: thinking, text: 'A Lupa consulta os dados territoriais e os indicadores calculados antes de responder.' },
  { key: 'speaking', label: 'Explicação', img: speaking, text: 'O resultado volta como texto, acompanhado dos dados estruturados que o sustentam.' },
  { key: 'success', label: 'Resultado', img: success, text: 'Distritos citados na resposta podem ser abertos no mapa, com a ficha territorial completa.' },
  { key: 'uncertain', label: 'Incerteza', img: uncertain, text: 'Toda resposta vem com ressalvas: os indicadores orientam a investigação, não garantem resultado.' },
];

export default function LandingLupa() {
  const [active, setActive] = useState('greeting');
  const [ref, inView] = useInView();
  const current = STATES.find((state) => state.key === active) ?? STATES[0];

  return (
    <section className="lp-lupa" id="lupa" aria-labelledby="lp-lupa-title">
      <div className="lp-section">
        <header className="lp-section__head">
          <p className="lp-eyebrow">Conheça a Lupa</p>
          <h2 id="lp-lupa-title" className="lp-h2">
            Uma cidade complexa merece uma explicação que faça sentido.
          </h2>
        </header>

        <div ref={ref} className="lp-reveal lp-lupa__grid" data-in={inView}>
          <div className="lp-lupa__stage">
            <img key={current.key} className="lp-lupa__img" src={current.img} width="640" height="640" alt={`Lupa, ${current.label.toLowerCase()}`} />
          </div>

          <div className="lp-lupa__panel">
            <div className="lp-lupa__tabs" role="group" aria-label="Expressões da Lupa">
              {STATES.map((state) => (
                <button
                  type="button"
                  key={state.key}
                  className="lp-chip"
                  aria-pressed={state.key === active}
                  onClick={() => setActive(state.key)}
                >
                  {state.label}
                </button>
              ))}
            </div>
            <p className="lp-lupa__text" aria-live="polite">
              {current.text}
            </p>
            <Button as={Link} to="/workspace">
              Conhecer a experiência
            </Button>
          </div>
        </div>

        <figure className="lp-lupa__figure">
          <img
            src={capture}
            width="1600"
            height="1000"
            loading="lazy"
            alt="Captura do APOKET: ficha territorial de Itaquera ao lado do mapa de população dos distritos."
          />
          <figcaption>
            Captura real do produto: ficha territorial de Itaquera, com fontes (IBGE, Censo 2022; IPVS; Overture Maps).
          </figcaption>
        </figure>
      </div>
    </section>
  );
}