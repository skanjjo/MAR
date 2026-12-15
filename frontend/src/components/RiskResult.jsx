import React from 'react';
import { dateLabel, decimal, percent, riskLabel } from '../api';

export default function RiskResult({ result }) {
  return <article className="panel" aria-live="polite"><h3>Tahmin sonucu</h3>
            <div className={'probability ' + result.risk_level.toLowerCase()}>{percent(result.probability)}</div>
            <dl className="stats"><dt>Risk seviyesi</dt><dd>{riskLabel(result.risk_level)}</dd><dt>Tahmin edilen sonuç</dt><dd>{result.predicted_class ? 'Gecikti' : 'Gecikmedi'}</dd>
              <dt>Analiz zamanı</dt><dd>{dateLabel(result.predicted_at, true)}</dd><dt>Girdi uyumluluğu</dt><dd>Doğrulandı</dd>
              <dt>Beklenen kayıp</dt><dd>{result.expected_loss == null ? '—' : decimal(result.expected_loss) + ' ' + result.currency}</dd></dl>
  </article>;
}
