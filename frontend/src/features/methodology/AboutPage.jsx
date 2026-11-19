import { Link } from 'react-router-dom';
import LupaMascot from '../lupa/components/LupaMascot.jsx';
import '../../shared/ui/Editorial.css';

export default function AboutPage() {
  return (
    <article className="edit">
      <header className="edit__head">
        <LupaMascot state="greeting" size={96} autoBlink />
        <h1>Sobre o APOKET</h1>
        <p className="edit__lead">Onde abrir. Onde falta. Onde importa.</p>
      </header>

      <section className="edit__section" aria-labelledby="a-purpose">
        <h2 id="a-purpose">Propósito</h2>
        <p>
          O APOKET é uma plataforma de inteligência territorial. Ela reúne dados demográficos, socioeconômicos,
          comerciais e geográficos para ajudar quem pensa em abrir um estabelecimento físico a investigar onde faz
          sentido olhar primeiro, e para ajudar moradores a entender melhor o próprio território.
        </p>
        <p>O primeiro recorte são os 96 distritos administrativos do município de São Paulo.</p>
      </section>

      <section className="edit__section" aria-labelledby="a-origin">
        <h2 id="a-origin">Origem</h2>
        <p>
          O projeto foi desenvolvido para a FIAP Global Solution 2026.2, no eixo CitizenTech: tecnologia a serviço da
          vida nas cidades.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="a-who">
        <h2 id="a-who">Para quem é</h2>
        <ul>
          <li>
            <strong>Empreendedores</strong> que querem uma primeira triagem de territórios, antes de ir a campo.
          </li>
          <li>
            <strong>Moradores</strong> que querem ver o que os dados públicos mostram sobre o seu distrito e registrar
            uma necessidade local.
          </li>
        </ul>
        <p>Uma mesma pessoa pode ser as duas coisas. Os modos não são excludentes.</p>
      </section>

      <section className="edit__section" aria-labelledby="a-how">
        <h2 id="a-how">Como funciona</h2>
        <p>
          Quatro partes trabalham juntas: engenharia de dados, Machine Learning, a Lupa (que conduz a conversa) e esta
          interface. Você não precisa entender de Machine Learning para usar o produto, e a{' '}
          <Link to="/metodologia">metodologia</Link> explica cada etapa para quem quiser se aprofundar.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="a-resp">
        <h2 id="a-resp">Responsabilidade</h2>
        <p className="edit__callout">
          O APOKET indica prioridade de investigação. Não prevê lucro, faturamento nem demanda, e não substitui a visita
          ao local, a pesquisa de mercado ou a análise de um profissional.
        </p>
        <ul>
          <li>Pontos mapeados não equivalem a estabelecimentos em funcionamento.</li>
          <li>Os dados têm datas e fontes diferentes, e cada indicador mostra a sua.</li>
          <li>O texto da Lupa é redigido por um modelo de linguagem e pode conter erros. Vale o dado estruturado.</li>
          <li>Os grupos de distritos são exploratórios e ainda dependem de revisão humana.</li>
        </ul>
        <p>
          Sobre o tratamento do que você digita, veja a <Link to="/privacidade">privacidade</Link>.
        </p>
      </section>
    </article>
  );
}
