import LandingHeader from './components/LandingHeader.jsx';
import LandingHero from './sections/LandingHero.jsx';
import LandingRealities from './sections/LandingRealities.jsx';
import LandingConnection from './sections/LandingConnection.jsx';
import LandingLupa from './sections/LandingLupa.jsx';
import { LandingPipeline, LandingData, LandingTransparency } from './sections/LandingIntelligence.jsx';
import { LandingPaths, LandingClosing } from './sections/LandingFinale.jsx';
import './styles/landing.css';
import './styles/sections.css';

export default function LandingPage() {
  return (
    <div className="landing">
      <a className="skip-link" href="#conteudo">
        Ir para o conteúdo
      </a>
      <LandingHeader />
      <main id="conteudo" tabIndex={-1}>
        <LandingHero />
        <LandingRealities />
        <LandingConnection />
        <LandingLupa />
        <LandingPipeline />
        <LandingData />
        <LandingTransparency />
        <LandingPaths />
      </main>
      <LandingClosing />
    </div>
  );
}