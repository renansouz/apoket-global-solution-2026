import { useEffect, useState } from 'react';
import idle from '../../../assets/lupa/lupa-idle.png';
import greeting from '../../../assets/lupa/lupa-greeting.png';
import listening from '../../../assets/lupa/lupa-listening.png';
import thinking from '../../../assets/lupa/lupa-thinking.png';
import speaking from '../../../assets/lupa/lupa-speaking.png';
import success from '../../../assets/lupa/lupa-success.png';
import uncertain from '../../../assets/lupa/lupa-uncertain.png';
import blink from '../../../assets/lupa/lupa-blink.png';

export const LUPA_IMAGES = { idle, greeting, listening, thinking, speaking, success, uncertain, blink };

export const LUPA_LABELS = {
  idle: 'em repouso',
  greeting: 'dando boas-vindas',
  listening: 'ouvindo',
  thinking: 'pensando',
  speaking: 'explicando',
  success: 'com resultado',
  uncertain: 'com incerteza',
  blink: 'piscando',
};

function prefersReducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
}

/**
 * @param {{ state?: keyof typeof LUPA_IMAGES, size?: number, autoBlink?: boolean,
 *           decorative?: boolean, className?: string }} props
 */
export default function LupaMascot({
  state = 'idle',
  size = 120,
  autoBlink = false,
  decorative = true,
  className = '',
}) {
  const [blinking, setBlinking] = useState(false);

  useEffect(() => {
    if (!autoBlink || (state !== 'idle' && state !== 'greeting') || prefersReducedMotion()) return undefined;
    let cancelled = false;
    let waitTimer;
    let blinkTimer;

    const schedule = () => {
      waitTimer = setTimeout(() => {
        if (cancelled) return;
        setBlinking(true);
        blinkTimer = setTimeout(() => {
          setBlinking(false);
          if (!cancelled) schedule();
        }, 140);
      }, 4000 + Math.random() * 3000);
    };

    schedule();
    return () => {
      cancelled = true;
      clearTimeout(waitTimer);
      clearTimeout(blinkTimer);
      setBlinking(false);
    };
  }, [autoBlink, state]);

  const shown = blinking ? 'blink' : LUPA_IMAGES[state] ? state : 'idle';

  return (
    <img
      className={className}
      src={LUPA_IMAGES[shown]}
      alt={decorative ? '' : `Lupa, ${LUPA_LABELS[shown]}`}
      aria-hidden={decorative ? true : undefined}
      style={{ width: size, height: 'auto' }}
      draggable={false}
    />
  );
}