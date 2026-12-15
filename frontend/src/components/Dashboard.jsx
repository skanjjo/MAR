import React, { useEffect, useState } from 'react';
import { api, categoryLabel, count, title } from '../api';
import { Bars, Matrix, Numeric } from './Charts';
import DataForm from './DataForm';
import GeographicRisk from './GeographicRisk';
import DataTable from './DataTable';
import Header from './Header';
import Navigation, { sections } from './Navigation';
import KPICards from './KPICards';
import RiskResult from './RiskResult';


function Section({ index, children }) {
  const [id, label] = sections[index];
  return <section id={id}><div className="section-heading"><h2>{label}</h2></div>{children}</section>;
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState(null);
  const refresh = () => setRevision(n => n + 1);
  useEffect(() => {
    const controller = new AbortController();
    const request = path => api(path, { signal: controller.signal });
    setError('');
    async function load() {
      try {
        const [dashboard, sets, options, distributions, correlation, geography] = await Promise.all(
          ['/dashboard', '/datasets', '/options', '/analysis/distributions', '/analysis/correlation', '/analysis/geography'].map(request));
        const quality = await request('/datasets/' + sets[0].id + '/quality');
        setData({ dashboard, options, distributions, correlation, geography, quality });
      } catch (failure) {
        if (failure.name !== 'AbortError') setError(failure.message);
      }
    }
    load();
    return () => controller.abort();
  }, [revision]);

  const overview = data?.dashboard;
  return <>
    <Header />
    <Navigation />
    <main className="container">
      {error && <p className="error panel" role="alert">{error}</p>}
      {!data && !error && <p className="panel" role="status">Panel yükleniyor…</p>}
      {data && <>
        <Section index={0}>
          <KPICards overview={overview} />
        </Section>
        <Section index={1}>
          <div className="cards">
            <article className="panel"><h3>Veri kalitesi</h3><dl className="stats">
              <dt>Ham veri satırları</dt><dd>{count(data.quality.raw_rows)}</dd><dt>Birebir yinelenen satırlar</dt><dd>{count(data.quality.duplicate_rows)}</dd>
              <dt>Geçersiz satırlar</dt><dd>{count(data.quality.invalid_rows)}</dd><dt>Benzersiz siparişler</dt><dd>{count(data.quality.orders)}</dd>
            </dl><details><summary>Sütunlara göre eksik değerler</summary><Bars entries={Object.entries(data.quality.missing).filter(([, n]) => n > 0).map(([key, n]) => [title(key), n])} /></details>
              <details><summary>Çeyrekler arası açıklığa göre aykırı değerler</summary><Bars entries={Object.entries(data.quality.outliers_iqr).map(([k, n]) => [title(k), n])} /></details>
            </article>
            <article className="panel"><h3>Sayısal korelasyon</h3><Matrix matrix={data.correlation} /></article>
          </div>
          <div className="cards">{Object.entries(data.distributions.numeric).map(([key, value]) => <Numeric key={key} field={key} data={value} />)}</div>
          <div className="cards">{Object.entries(data.distributions.categorical).filter(([key]) => key !== 'order_region').map(([key, groups]) =>
            <article className="panel" key={key}><h3>{title(key)} · kalem sayıları</h3><Bars entries={Object.entries(groups).slice(0, 10).map(([label, n]) => [categoryLabel(key, label), n])} /></article>)}</div>
        </Section>
        <Section index={2}>
          <GeographicRisk countries={data.geography} />
        </Section>
        <Section index={3}>
          <div className="laboratory"><article className="panel"><h3>Yeni sipariş</h3><DataForm categories={data.options.categories} countryRoutes={data.options.country_routes}
            onSave={async body => { const record = await api('/records', { method: 'POST', body: JSON.stringify(body) }); setResult(record.latest_prediction); refresh(); }} /></article>
          {result && <RiskResult result={result} />}</div>
        </Section>
        <Section index={4}><article className="panel"><DataTable revision={revision} categories={data.options.categories} countryRoutes={data.options.country_routes} refresh={refresh} /></article></Section>
      </>}
    </main>
  </>;
}
