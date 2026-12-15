import React, { useEffect, useRef } from 'react';
import { dateLabel, percent, riskLabel } from '../api';
import DataForm from './DataForm';

export default function EditRecordModal({ modal, setModal, history, categories, countryRoutes, action, openHistory }) {
  const dialog = useRef(null);
  useEffect(() => {
    if (modal && !dialog.current.open) dialog.current.showModal();
    if (!modal && dialog.current.open) dialog.current.close();
  }, [modal]);

  return <dialog ref={dialog} onClose={() => setModal(null)}>{modal && <>
      <div className="row"><h3>{({ edit: 'Siparişi düzenle', outcome: 'Gerçekleşen sonuç', history: 'Tahmin geçmişi', delete: 'Siparişi sil' })[modal.type]}</h3>
        <button autoFocus onClick={() => setModal(null)}>Kapat</button></div>
      {modal.type === 'edit' && <DataForm categories={categories} countryRoutes={countryRoutes} record={modal.record}
        onSave={body => action('PUT', modal.record, body)} />}
      {modal.type === 'history' && <>
        {history.items.map(p => <p key={p.id}>{dateLabel(p.predicted_at, true)} · {percent(p.probability)} · {riskLabel(p.risk_level)}
          {modal.record.actual_result != null && ' · ' + (p.predicted_class === modal.record.actual_result ? 'Gerçekleşen sonuçla eşleşiyor' : 'Gerçekleşen sonuçtan farklı')}</p>)}
        {!history.items.length && <p>Henüz tahmin yok.</p>}
        <button disabled={history.page <= 1} onClick={() => openHistory(modal.record, history.page - 1)}>Önceki</button>
        <button disabled={history.page >= history.pages} onClick={() => openHistory(modal.record, history.page + 1)}>Sonraki</button>
      </>}
      {modal.type === 'outcome' && <form onSubmit={async event => {
        event.preventDefault();
        const value = new FormData(event.currentTarget).get('actual_result');
        try { await action('PATCH', modal.record, { actual_result: Number(value) }, '/outcome'); }
        catch (e) { setModal({ ...modal, error: e.message }); }
      }}><label>Gerçekleşen sevkiyat sonucu<select name="actual_result" required defaultValue={modal.record.actual_result ?? ''}>
        <option value="">Seçin…</option><option value="0">Gecikmedi</option><option value="1">Gecikti</option>
      </select></label><button className="primary">Sonucu kaydet</button></form>}
      {modal.type === 'delete' && <><p>{modal.record.order_reference} numaralı sipariş etkin kayıtlardan kaldırılsın mı?</p>
        <button className="destructive" onClick={async () => {
          try { await action('DELETE', modal.record); } catch (e) { setModal({ ...modal, error: e.message }); }
        }}>Silmeyi onayla</button></>}
      {modal.error && <p className="error">{modal.error}</p>}
    </>}</dialog>;
}
