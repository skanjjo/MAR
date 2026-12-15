import React, { useRef, useState } from 'react';
import { categoryLabel, title } from '../api';
import { continents, countryContinent } from '../geography';

export default function DataForm({ categories, countryRoutes, record = {}, onSave }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const pending = useRef(false);
  const [continent, setContinent] = useState(() => countryContinent(record.order_country));
  const [country, setCountry] = useState(record.order_country ?? '');
  const countries = Object.keys(countryRoutes).filter(name => countryContinent(name) === continent)
    .sort((a, b) => categoryLabel('order_country', a).localeCompare(categoryLabel('order_country', b), 'tr'));

  async function submit(event) {
    event.preventDefault();
    if (pending.current) return;
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    const route = countryRoutes[body.order_country];
    if (!route) {
      setError('Tahmin yapabilmek için bir ülke seçin.');
      return;
    }
    Object.assign(body, body.order_country === record.order_country
      ? { market: record.market, order_region: record.order_region }
      : route);
    body.discount_rate = (Number(body.discount_rate) / 100).toFixed(6);
    body.currency = body.currency.toUpperCase();
    pending.current = true;
    setBusy(true);
    setError('');
    try {
      await onSave(body);
      if (!record.id) {
        form.reset();
        setContinent('');
        setCountry('');
      }
    } catch (failure) {
      setError(failure.message);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  return <form onSubmit={submit}><div className="form-grid">
    <label>Sipariş numarası<input required name="order_reference" maxLength="96" defaultValue={record.order_reference} /></label>
    <label>Sipariş tarihi ve saati<input required type="datetime-local" name="order_datetime" defaultValue={record.order_datetime?.slice(0, 16)} /></label>
    <label>Miktar<input required type="number" min="1" name="quantity" defaultValue={record.quantity} /></label>
    <label>Birim fiyat<input required type="number" min="0" step=".00001" name="product_price" defaultValue={record.product_price} /></label>
    <label>İndirim (%)<input required type="number" min="0" max="100" step=".0001" name="discount_rate" defaultValue={record.discount_rate == null ? '' : Number((record.discount_rate * 100).toFixed(4))} /></label>
    <label>Planlanan sevkiyat süresi (gün)<input required type="number" min="0" name="scheduled_days" defaultValue={record.scheduled_days} /></label>
    <label>Kıta
      <select required value={continent} onChange={event => {
        setContinent(event.target.value);
        setCountry('');
      }}>
        <option value="">Kıta seçin</option>
        {continents.map(({ name }) => <option key={name}>{name}</option>)}
      </select>
    </label>
    <label>Ülke
      <select required name="order_country" value={country} disabled={!countries.length}
        onChange={event => setCountry(event.target.value)}>
        <option value="">{continent && !countries.length ? 'Bu kıta için ülke yok' : 'Ülke seçin'}</option>
        {countries.map(name => <option key={name} value={name}>{categoryLabel('order_country', name)}</option>)}
      </select>
    </label>
    {Object.entries(categories).filter(([name]) => !['order_region', 'market', 'order_country'].includes(name)).map(([name, options]) =>
      <label key={name}>{title(name)}<select required name={name} defaultValue={record[name] || ''}>
        <option value="">Bir seçenek seçin</option>{options.filter(option => name !== 'customer_segment' || option !== 'Home Office' || record[name] === option).map(option => <option key={option} value={option}>{categoryLabel(name, option)}</option>)}
      </select></label>)}
    <label>Gecikme halinde tahmini kayıp<input type="number" min="0" step=".01" name="conditional_loss" defaultValue={record.conditional_loss ?? ''} /></label>
    <label>Kaybın para birimi<input name="currency" maxLength="3" pattern="[A-Za-z]{3}" placeholder="Örn. TRY" defaultValue={record.currency ?? ''} /></label>
  </div><button className="primary" disabled={busy || !country}>{busy ? 'Analiz ediliyor…' : 'Kaydet ve analiz et'}</button>
    {error && <p className="error" role="alert">{error}</p>}
  </form>;
}
