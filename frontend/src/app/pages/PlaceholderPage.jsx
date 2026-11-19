import { Link } from 'react-router-dom';
import Button from '../../shared/ui/Button.jsx';
import LupaMascot from '../../features/lupa/components/LupaMascot.jsx';

export default function PlaceholderPage({ title, description, notFound = false }) {
  return (
    <div className="page">
      <LupaMascot state={notFound ? 'uncertain' : 'idle'} size={112} />
      <h1>{title}</h1>
      <p>
        {notFound
          ? 'Não encontrei esta página. Volte ao workspace para continuar.'
          : (description ?? 'Esta página ainda não está disponível.')}
      </p>
      <Button as={Link} to="/workspace" variant="secondary">
        Ir para o workspace
      </Button>
    </div>
  );
}
