import { Link, NavLink, Outlet, useLocation, useSearchParams } from 'react-router-dom';
import logo from '../../assets/brand/apoket-logo.png';
import ThemeToggle from './ThemeToggle.jsx';
import './AppLayout.css';

const NAV = [{ to: '/metodologia', label: 'Metodologia' }];

const DISTRICT_RE = /^\d{7,12}$/;

/** Os dois modos de uso. O distrito escolhido em um modo acompanha a pessoa ao outro. */
function modeLinks(district) {
  return [
    {
      to: district ? `/workspace?view=map&district=${district}` : '/workspace',
      path: '/workspace',
      label: 'Empreendedor',
      hint: 'Investigar onde abrir um negócio',
    },
    {
      to: district ? `/participar?district=${district}` : '/participar',
      path: '/participar',
      label: 'Morador',
      hint: 'Entender o território e registrar uma necessidade',
    },
  ];
}

export default function AppLayout() {
  const { pathname } = useLocation();
  const isWorkspace = pathname.startsWith('/workspace');
  const [searchParams] = useSearchParams();
  const rawDistrict = searchParams.get('district');
  const district = rawDistrict && DISTRICT_RE.test(rawDistrict) ? rawDistrict : null;

  return (
    <div className="app-shell">
      <a className="skip-link" href="#conteudo">
        Ir para o conteúdo
      </a>
      <header className="app-header">
        <Link to="/" className="app-logo" aria-label="APOKET, ir para a página inicial">
          <img src={logo} alt="APOKET" />
        </Link>
        <nav className="app-nav" aria-label="Principal">
          <div className="app-modes" role="group" aria-label="Modo de uso">
            {modeLinks(district).map((item) => (
              <NavLink key={item.path} to={item.to} title={item.hint} className={() => (pathname.startsWith(item.path) ? 'is-mode-active' : undefined)} aria-current={pathname.startsWith(item.path) ? 'page' : undefined}>
                {item.label}
              </NavLink>
            ))}
          </div>
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <ThemeToggle />
      </header>
      <main id="conteudo" tabIndex={-1} className="app-main">
        <Outlet />
      </main>
      {!isWorkspace && (
        <footer className="app-footer">
          <Link to="/privacidade">Privacidade</Link>
          <Link to="/sobre">Sobre</Link>
          <span>APOKET · FIAP Global Solution 2026.2</span>
        </footer>
      )}
    </div>
  );
}