import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import logo from '../../../assets/landing/apoket-logo-trim.png';
import ThemeToggle from '../../../app/layouts/ThemeToggle.jsx';
import Button from '../../../shared/ui/Button.jsx';

const PROBE_Y = 28;

const LINKS = [
  { href: '#lupa', label: 'A Lupa' },
  { href: '#como-funciona', label: 'Como funciona' },
  { href: '#dados', label: 'Os dados' },
];

export default function LandingHeader() {
  const [tone, setTone] = useState('stage');

  useEffect(() => {
    let frame = 0;

    const update = () => {
      frame = 0;
      let onStage = false;
      document.querySelectorAll('.lp-stage').forEach((element) => {
        const rect = element.getBoundingClientRect();
        if (rect.top <= PROBE_Y && rect.bottom > PROBE_Y) onStage = true;
      });
      setTone(onStage ? 'stage' : 'page');
    };

    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };

    update();
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    return () => {
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
      if (frame) cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <header className="lp-header" data-tone={tone}>
      <div className="lp-header__inner">
        <Link to="/" className="lp-header__logo" aria-label="APOKET, início">
          <img src={logo} alt="APOKET" width="44" height="28" />
        </Link>
        <nav className="lp-header__nav" aria-label="Seções da página">
          {LINKS.map((link) => (
            <a key={link.href} href={link.href}>
              {link.label}
            </a>
          ))}
        </nav>
        <div className="lp-header__actions">
          <ThemeToggle />
          <Button as={Link} to="/workspace" size="sm">
            Começar com a Lupa
          </Button>
        </div>
      </div>
    </header>
  );
}