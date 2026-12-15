import React from 'react';
import { count, decimal, percent, title } from '../api';

export function Bars({ entries, rate = false }) {
  const max = rate ? 1 : Math.max(1, ...entries.map(([, value]) => value));
  return <ul className="bars">{entries.map(([label, value]) =>
    <li key={label}><span>{label}</span><div className="track"><i style={{ width: (100 * value / max) + '%' }} /></div>
      <b>{rate ? percent(value) : count(value)}</b></li>)}</ul>;
}

export function Numeric({ field, data }) {
  const { counts, edges } = data.histogram;
  const [minimum, lower, median, upper, maximum] = data.quartiles;
  const scale = value => 12 + 276 * (value - minimum) / (maximum - minimum || 1);
  const biggest = Math.max(1, ...counts);
  return <article className="panel"><h3>{title(field)}</h3>
    <svg viewBox="0 0 300 104" role="img" aria-label={title(field) + ' histogramı'}>
      {counts.map((value, i) => <rect key={i} x={12 + i * 23} y={86 - 68 * value / biggest} width="19" height={68 * value / biggest}><title>{decimal(edges[i])}–{decimal(edges[i + 1])}: {value}</title></rect>)}
      <text x="12" y="101">{decimal(edges[0])}</text><text x="288" y="101" textAnchor="end">{decimal(edges.at(-1))}</text>
    </svg>
    <svg viewBox="0 0 300 50" role="img" aria-label={title(field) + ' kutu grafiği'}>
      <path d={'M12 20H' + scale(maximum)} className="gridline" />
      <rect x={scale(lower)} y="10" width={Math.max(1, scale(upper) - scale(lower))} height="20" />
      <path d={'M' + scale(median) + ' 7V33'} className="gridline" />
      <text x="12" y="46">Ortanca {decimal(median)}</text>
    </svg>
  </article>;
}

export function Matrix({ matrix }) {
  const fields = Object.keys(matrix);
  return <div className="table-wrap"><table><caption>Sayısal korelasyon tablosu</caption><thead><tr><th>Özellik</th>{fields.map(field => <th key={field}>{title(field)}</th>)}</tr></thead>
    <tbody>{fields.map(field => <tr key={field}><th scope="row">{title(field)}</th>
      {fields.map(other => <td key={other}>{decimal(matrix[field][other])}</td>)}</tr>)}</tbody>
  </table></div>;
}
