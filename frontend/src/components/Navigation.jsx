import React, { useEffect, useState } from 'react';

export const sections = [
  ['overview', 'Genel Bakış'], ['analysis', 'Veri Analizi'],
  ['risk', 'Risk Analizi'], ['laboratory', 'Tahmin'], ['records', 'Kayıtlar'],
];
const currentSection = () => window.location.hash.slice(1) || 'overview';

export default function Navigation() {
  const [active, setActive] = useState(currentSection);
  useEffect(() => {
    const update = () => setActive(currentSection());
    window.addEventListener('hashchange', update);
    return () => window.removeEventListener('hashchange', update);
  }, []);

  return <nav aria-label="Panel bölümleri"><div className="container navigation">{sections.map(([id, label]) =>
    <a key={id} href={'#' + id} aria-current={id === active ? 'location' : undefined}>{label}</a>)}</div></nav>;
}
