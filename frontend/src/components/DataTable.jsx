import React, { useEffect, useState } from 'react';
import { api, categoryLabel, dateLabel, riskLabel } from '../api';
import EditRecordModal from './EditRecordModal';

export default function DataTable({ revision, categories, countryRoutes, refresh }) {
  const [filters, setFilters] = useState({});
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [modal, setModal] = useState(null);
  const [history, setHistory] = useState(null);
  useEffect(() => {
    const abort = new AbortController();
    setError('');
    api('/records?' + new URLSearchParams({ ...filters, page }), { signal: abort.signal }).then(setData).catch(e => {
      if (e.name !== 'AbortError') setError(e.message);
    });
    return () => abort.abort();
  }, [page, filters, revision]);
  async function action(method, record, body, suffix = '') {
    await api('/records/' + record.id + suffix, { method, body: body && JSON.stringify(body) });
    setModal(null);
    refresh();
  }

  async function openHistory(record, next = 1) {
    try {
      setHistory(await api('/records/' + record.id + '/predictions?page=' + next));
      setModal({ type: 'history', record });
    } catch (e) {
      setError(e.message);
    }
  }

  return <><form className="filters" onSubmit={event => {
    event.preventDefault();
    setPage(1);
    setFilters(Object.fromEntries(new FormData(event.currentTarget)));
  }}>
    <label>Sipariş numarası<input name="search" type="search" placeholder="Sipariş ara" /></label>
    <label>Kaynak<select name="source_type"><option value="">Tüm kaynaklar</option><option value="historical">Tarihsel</option><option value="manual">Manuel</option></select></label>
    <label>Risk<select name="risk_level"><option value="">Tüm seviyeler</option>{['Low', 'Medium', 'High', 'Critical'].map(x => <option key={x} value={x}>{riskLabel(x)}</option>)}</select></label>
    <label>Başlangıç<input type="date" name="from" /></label><label>Bitiş<input type="date" name="to" /></label>
    <button>Filtrele</button><a className="button" href="#laboratory">Yeni sipariş</a>
  </form>
  {error && <p className="error" role="alert">{error}</p>}
  <div className="table-wrap"><table><caption>Sipariş kayıtları tablosu</caption><thead><tr>{['Sipariş', 'Kalem', 'Kaynak', 'Tarih', 'Gönderim türü', 'Risk', 'Gerçekleşen sonuç', 'İşlemler'].map(x => <th scope="col" key={x}>{x}</th>)}</tr></thead>
    <tbody>{data?.items.map(record => <tr key={record.id}>
      <td>{record.order_reference}</td><td>{record.source_type === 'manual' ? '—' : record.order_item_reference}</td>
      <td>{record.source_type === 'manual' ? 'Manuel' : 'Tarihsel'}</td><td>{dateLabel(record.order_datetime)}</td><td>{categoryLabel('shipping_mode', record.shipping_mode)}</td>
      <td>{riskLabel(record.latest_prediction?.risk_level)}</td><td>{record.actual_result == null ? '—' : record.actual_result ? 'Gecikti' : 'Gecikmedi'}</td>
      <td>{record.source_type === 'manual' ? <div className="record-actions">
        <button onClick={() => setModal({ type: 'edit', record })}>Düzenle</button>
        <button onClick={() => setModal({ type: 'outcome', record })}>Sonuç</button>
        <button onClick={() => openHistory(record)}>Geçmiş</button>
        <button className="destructive" onClick={() => setModal({ type: 'delete', record })}>Sil</button>
      </div> : <span className="muted">Salt okunur</span>}</td>
    </tr>)}</tbody></table></div>
    {!data ? <p>Kayıtlar yükleniyor…</p> : !data.items.length && <p>Eşleşen kayıt bulunamadı.</p>}
    {data && <div className="pagination" aria-label="Kayıt sayfaları">
      <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Önceki</button>
      <button disabled={page >= data.pages} onClick={() => setPage(page + 1)}>Sonraki</button></div>}
    <EditRecordModal {...{ modal, setModal, history, categories, countryRoutes, action, openHistory }} /></>;
}
