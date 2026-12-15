import React, { useState } from 'react';
import { categoryLabel, count, percent } from '../api';
import { continents, countryContinent } from '../geography';

function RiskTable({ heading, caption, items, label }) {
  return <div className="table-wrap">
    <table>
      <caption>{caption}</caption>
      <thead><tr><th scope="col">{heading}</th><th scope="col">Sipariş kalemi</th><th scope="col">Gecikme oranı</th></tr></thead>
      <tbody>{items.map(({ name, total, late }) => <tr key={name}>
        <th scope="row">{label(name)}</th>
        <td>{count(total)}</td>
        <td>{total ? percent(late / total) : 'Veri yok'}</td>
      </tr>)}</tbody>
    </table>
  </div>;
}

export default function GeographicRisk({ countries }) {
  const [continent, setContinent] = useState('');
  const totals = continents.map(({ name }) => ({ name, total: 0, late: 0 }));
  const byContinent = new Map(totals.map(row => [row.name, row]));
  for (const country of countries) {
    const row = byContinent.get(countryContinent(country.name));
    if (row) {
      row.total += country.total;
      row.late += country.late;
    }
  }
  const label = name => categoryLabel('order_country', name);
  const filtered = countries.filter(row => !continent || countryContinent(row.name) === continent)
    .sort((a, b) => label(a.name).localeCompare(label(b.name), 'tr'));
  return <div className="cards">
    <article className="panel">
      <h3>Kıtalara göre gecikme</h3>
      <RiskTable heading="Kıta" caption="Kıtalara göre gecikme tablosu" items={totals} label={name => name} />
    </article>
    <article className="panel">
      <h3>Ülkelere göre gecikme</h3>
      <label className="continent-filter">Kıta filtresi
        <select value={continent} onChange={event => setContinent(event.target.value)}>
          <option value="">Tüm kıtalar</option>
          {continents.map(({ name }) => <option key={name}>{name}</option>)}
        </select>
      </label>
      {filtered.length ? <div className="scroll" tabIndex={0} aria-label="Ülke gecikme sonuçları">
        <RiskTable heading="Ülke" caption="Ülkelere göre gecikme tablosu" items={filtered} label={label} />
      </div> : <p className="muted">Bu kıta için sonuç yok.</p>}
    </article>
  </div>;
}
