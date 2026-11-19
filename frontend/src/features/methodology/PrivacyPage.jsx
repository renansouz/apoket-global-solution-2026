import { Link } from 'react-router-dom';
import '../../shared/ui/Editorial.css';

const STORAGE = [
  ['Identificador da conversa', 'sessionStorage', 'Fica só nesta aba e some quando ela é fechada. "Nova conversa" também pede ao servidor que apague a sessão.'],
  ['Preferência de tema', 'localStorage', 'Guarda se você escolheu o tema claro ou escuro.'],
  ['Necessidades registradas', 'localStorage', 'Distrito, serviço e importância, apenas neste navegador. O comentário não é guardado aqui.'],
];

export default function PrivacyPage() {
  return (
    <article className="edit">
      <header className="edit__head">
        <h1>Privacidade</h1>
        <p className="edit__lead">
          O que acontece com o que você digita e escolhe no APOKET. Descrevemos apenas as práticas que existem hoje.
        </p>
      </header>

      <section className="edit__section" aria-labelledby="p-lupa">
        <h2 id="p-lupa">Conversa com a Lupa</h2>
        <p>
          As mensagens que você envia à Lupa são processadas por um provedor externo de inteligência artificial (Groq)
          para redigir a resposta. Também enviamos o contexto que você escolheu: categoria, distrito selecionado e
          distrito de comparação.
        </p>
        <p className="edit__callout">
          Não compartilhe informações pessoais ou sensíveis nas mensagens. O APOKET não precisa de nome, e-mail,
          telefone nem endereço para funcionar.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="p-server">
        <h2 id="p-server">No servidor da Lupa</h2>
        <p>
          Para manter o fio da conversa, o servidor associa o histórico ao identificador da sua sessão. Neste ambiente
          esse histórico fica apenas na memória do servidor, sem gravação em disco ou banco, e é perdido quando o
          servidor reinicia. Ao usar "Nova conversa", o aplicativo pede ao servidor que apague a sessão.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="p-storage">
        <h2 id="p-storage">O que fica no seu navegador</h2>
        <div className="edit__table-wrap">
          <table className="edit__table">
            <thead>
              <tr>
                <th scope="col">Informação</th>
                <th scope="col">Onde</th>
                <th scope="col">Detalhe</th>
              </tr>
            </thead>
            <tbody>
              {STORAGE.map(([name, where, detail]) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>{where}</td>
                  <td>{detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Você pode apagar as necessidades registradas a qualquer momento, em{' '}
          <Link to="/participar">Participar</Link>, ou limpando os dados do site no navegador.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="p-feedback">
        <h2 id="p-feedback">Participação do morador</h2>
        <p>
          Neste ambiente, o registro de uma necessidade fica salvo só no seu dispositivo. Os números que você vê em
          "Seus registros" vêm dele e não representam a opinião de outros moradores nem da população do distrito.
        </p>
        <p>
          O formulário bloqueia comentários com e-mail ou telefone. Se uma API de participação estiver configurada em
          algum ambiente, a tela informa que o envio foi feito a ela.
        </p>
      </section>

      <section className="edit__section" aria-labelledby="p-more">
        <h2 id="p-more">O que não fazemos</h2>
        <ul>
          <li>Não pedimos nem enviamos sua localização automaticamente.</li>
          <li>Não pedimos dados pessoais para consultar o mapa, a ficha ou a comparação.</li>
          <li>Não usamos o feedback local como estatística da população.</li>
        </ul>
        <p>
          Esta página será atualizada se as práticas mudarem. Para entender como os dados e o modelo funcionam, veja a{' '}
          <Link to="/metodologia">metodologia</Link>.
        </p>
      </section>
    </article>
  );
}
