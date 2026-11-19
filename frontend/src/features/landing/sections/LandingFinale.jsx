import { Link } from 'react-router-dom';
import Button from '../../../shared/ui/Button.jsx';
import useInView from '../hooks/useInView.js';
import logo from '../../../assets/landing/apoket-logo-trim.png';

export function LandingPaths() {
  const [ref, inView] = useInView();

  return (
    <section className="lp-paths" id="explorar" aria-labelledby="lp-paths-title">
      <div className="lp-section">
        <header className="lp-section__head">
          <p className="lp-eyebrow">Duas formas de explorar</p>
          <h2 id="lp-paths-title" className="lp-h2">
            Escolha por onde começar.
          </h2>
        </header>

        <div ref={ref} className="lp-reveal lp-paths__grid" data-in={inView}>
          <article className="lp-path lp-path--open">
            <span className="lp-path__dot" aria-hidden="true" />
            <h3 className="lp-path__title">Empreendedor</h3>
            <p className="lp-path__text">Entenda melhor onde sua próxima ideia pode fazer sentido.</p>
            <Button as={Link} to="/workspace">
              Explorar como empreendedor
            </Button>
          </article>

          <article className="lp-path lp-path--miss">
            <span className="lp-path__dot" aria-hidden="true" />
            <h3 className="lp-path__title">Morador</h3>
            <p className="lp-path__text">Conheça seu território e veja os dados de cada distrito no mapa.</p>
            <Button as={Link} to="/workspace?view=map" variant="secondary">
              Explorar como morador
            </Button>
            <p className="lp-path__soon">Registrar o que falta no seu território: em breve.</p>
          </article>
        </div>
      </div>
    </section>
  );
}

export function LandingClosing() {
  const [ref, inView] = useInView({ threshold: 0.35 });

  return (
    <section className="lp-stage lp-closing" aria-labelledby="lp-closing-title" data-in={inView}>
      <div ref={ref} className="lp-closing__inner">
        <div className="lp-closing__line" aria-hidden="true">
          <span className="lp-closing__dot lp-closing__dot--origin" />
          <span className="lp-closing__stroke" />
          <span className="lp-closing__dot lp-closing__dot--need" />
        </div>

        <h2 id="lp-closing-title" className="lp-closing__title">
          A cidade já tem histórias acontecendo. Agora você pode enxergar melhor onde fazer parte delas.
        </h2>

        <div className="lp-closing__actions">
          <Button as={Link} to="/workspace">
            Começar com a Lupa
          </Button>
          <Button as="a" href="#como-funciona" variant="secondary">
            Conhecer a metodologia
          </Button>
        </div>

        <img className="lp-closing__logo" src={logo} width="44" height="28" alt="APOKET" />
        <p className="lp-closing__sign">Onde abrir. Onde falta. Onde importa.</p>
      </div>

      <footer className="lp-footer">
        <p>APOKET · FIAP Global Solution 2026.2 · CitizenTech</p>
        <p>Dados públicos e estimativas de modelo. Não é promessa de lucro nem de demanda.</p>
      </footer>
    </section>
  );
}