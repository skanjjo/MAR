import React from 'react';
import { count, percent } from '../api';

export default function KPICards({ overview }) {
  return <div className="kpis">{[
            ['Toplam kayıt', count(overview.total)], ['Tarihsel kayıtlar', count(overview.historical)],
            ['Manuel kayıtlar', count(overview.manual)], ['Gerçekleşen gecikme oranı', percent(overview.historical_outcomes.late_rate)],
            ['Riskli tahmin sayısı', count(overview.predicted_risky)], ['Veri kalitesi · korunan satırlar', percent(overview.quality)],
          ].map(([label, value]) => <article className="panel kpi" key={label}><span>{label}</span><strong>{value}</strong></article>)}</div>;
}
