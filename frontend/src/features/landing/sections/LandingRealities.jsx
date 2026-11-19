import useInView from '../hooks/useInView.js';
import '../styles/realities.css';

export default function LandingRealities() {
  const [openRef, openIn] = useInView();
  const [missRef, missIn] = useInView();
  const [threadRef, threadIn] = useInView({ threshold: 0.4 });
  const [bridgeRef, bridgeIn] = useInView();

  return (
    <section className="lp-realities" id="duas-realidades" aria-labelledby="lp-realities-title">
      <div className="lp-realities__inner">
        <header className="lp-realities__head">
          <p className="lp-eyebrow">Duas realidades</p>
          <h2 id="lp-realities-title" className="lp-realities__title">
            A mesma cidade tem dois lados.
          </h2>
        </header>

        <div className="lp-realities__grid">
          <div ref={openRef} className="lp-reveal lp-real lp-real--open" data-in={openIn}>
            <span className="lp-real__dot" aria-hidden="true" />
            <p className="lp-real__label">Quem quer abrir</p>
            <h3 className="lp-real__statement">
              Tem o capital e a ideia. Só não sabe <em>onde</em>.
            </h3>
            <p className="lp-real__text">
              Abrir um negócio físico começa por uma pergunta de território: quantas pessoas vivem por perto, o que já
              existe, qual é o contexto social do bairro. As respostas existem, mas estão espalhadas em bases
              diferentes.
            </p>
          </div>

          <div ref={threadRef} className="lp-real__axis" data-in={threadIn} aria-hidden="true" />

          <div ref={missRef} className="lp-reveal lp-real lp-real--miss" data-in={missIn}>
            <span className="lp-real__dot" aria-hidden="true" />
            <p className="lp-real__label">Quem sente falta</p>
            <h3 className="lp-real__statement">
              Mora numa cidade enorme e anda longe para encontrar o que é básico.
            </h3>
            <p className="lp-real__text">
              Em alguns bairros, serviços do dia a dia ficam distantes de quem precisa deles. Perceber essa lacuna
              exige olhar todos os distritos com a mesma régua.
            </p>
          </div>
        </div>

        <p ref={bridgeRef} className="lp-reveal lp-realities__bridge" data-in={bridgeIn}>
          A cidade tem as duas realidades. <span>O que falta é enxergá-las juntas.</span>
        </p>
        <p className="lp-realities__note">Situações ilustrativas. Não são depoimentos nem casos reais.</p>
      </div>
    </section>
  );
}