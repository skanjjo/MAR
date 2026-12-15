import countries from './countries';

export async function api(path, options = {}) {
  let response;
  try {
    response = await fetch('/api' + path, {
      ...options, headers: { 'Content-Type': 'application/json', ...options.headers },
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Sunucuya bağlanılamadı.');
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(errorLabel(error.error, response.status));
  }
  return response.json();
}

const labels = {
  quantity: 'Miktar', product_price: 'Birim fiyat', discount_rate: 'İndirim oranı',
  scheduled_days: 'Planlanan sevkiyat süresi', shipping_mode: 'Gönderim türü',
  category_name: 'Ürün kategorisi', department_name: 'Ürün grubu', market: 'Pazar',
  order_country: 'Ülke', order_region: 'Bölge', customer_segment: 'Müşteri segmenti',
  payment_type: 'Ödeme türü', conditional_loss: 'Koşullu kayıp',
  accuracy: 'Doğruluk', precision: 'Kesinlik', recall: 'Duyarlılık', f1_score: 'F1 skoru',
  roc_auc: 'ROC-AUC', brier_score: 'Brier skoru',
  'Customer Lname': 'Müşteri soyadı', 'Customer Zipcode': 'Müşteri posta kodu',
  'Order Zipcode': 'Sipariş posta kodu', 'Product Description': 'Ürün açıklaması',
};

const categories = {
  shipping_mode: {
    'First Class': 'Hızlı gönderim (1 gün)', 'Same Day': 'Aynı gün teslimat (0 gün)',
    'Second Class': 'Ekonomik gönderim (2 gün)', 'Standard Class': 'Standart gönderim (4 gün)',
  },
  category_name: {
    Accessories: 'Aksesuarlar', 'Baseball & Softball': 'Beyzbol ve softbol',
    'Boxing & MMA': 'Boks ve MMA', 'Camping & Hiking': 'Kamp ve doğa yürüyüşü',
    'Cardio Equipment': 'Kardiyo ekipmanları', Cleats: 'Kramponlar', Electronics: 'Elektronik',
    Fishing: 'Balıkçılık', 'Fitness Accessories': 'Fitness aksesuarları',
    "Girls' Apparel": 'Kız çocuk giyim', 'Golf Apparel': 'Golf giyimi',
    'Golf Balls': 'Golf topları', 'Golf Gloves': 'Golf eldivenleri', 'Golf Shoes': 'Golf ayakkabıları',
    Hockey: 'Hokey', 'Hunting & Shooting': 'Avcılık ve atıcılık',
    'Indoor/Outdoor Games': 'İç ve dış mekân oyunları', Lacrosse: 'Lakros',
    "Men's Footwear": 'Erkek ayakkabıları', 'Shop By Sport': 'Spora göre alışveriş',
    'Tennis & Racquet': 'Tenis ve raket sporları', 'Trade-In': 'Takas',
    'Water Sports': 'Su sporları', "Women's Apparel": 'Kadın giyim',
  },
  department_name: {
    Apparel: 'Giyim', 'Fan Shop': 'Taraftar mağazası', Fitness: 'Fitness',
    Footwear: 'Ayakkabı', Golf: 'Golf', Outdoors: 'Açık hava',
  },
  market: {
    Africa: 'Afrika', Europe: 'Avrupa', LATAM: 'Latin Amerika',
    'Pacific Asia': 'Asya-Pasifik', USCA: 'ABD ve Kanada',
  },
  order_region: {
    Canada: 'Kanada', Caribbean: 'Karayipler', 'Central Africa': 'Orta Afrika',
    'Central America': 'Orta Amerika', 'Central Asia': 'Orta Asya',
    'East Africa': 'Doğu Afrika', 'East of USA': 'ABD Doğu', 'Eastern Asia': 'Doğu Asya',
    'Eastern Europe': 'Doğu Avrupa', 'North Africa': 'Kuzey Afrika',
    'Northern Europe': 'Kuzey Avrupa', Oceania: 'Okyanusya', 'South America': 'Güney Amerika',
    'South Asia': 'Güney Asya', 'South of  USA': 'ABD Güney', 'Southeast Asia': 'Güneydoğu Asya',
    'Southern Africa': 'Güney Afrika', 'Southern Europe': 'Güney Avrupa', 'US Center': 'ABD Orta',
    'West Africa': 'Batı Afrika', 'West Asia': 'Batı Asya', 'West of USA': 'ABD Batı',
    'Western Europe': 'Batı Avrupa',
  },
  customer_segment: { Consumer: 'Bireysel', Corporate: 'Kurumsal', 'Home Office': 'Ev ofisi' },
  payment_type: { CASH: 'Nakit', DEBIT: 'Banka kartı', PAYMENT: 'Ödeme', TRANSFER: 'Havale' },
};

const risks = { Low: 'Düşük', Medium: 'Orta', High: 'Yüksek', Critical: 'Kritik' };

const messages = {
  'Dataset has not been imported.': 'Veri seti henüz içe aktarılmadı.',
  'Analysis not available.': 'Analiz henüz hazır değil.',
  'Invalid pagination parameters.': 'Sayfalama parametreleri geçersiz.',
  'Record not found.': 'Kayıt bulunamadı.',
  'Historical records are read-only.': 'Tarihsel kayıtlar salt okunur.',
  'Invalid source type.': 'Kayıt kaynağı geçersiz.',
  'Invalid risk level.': 'Risk seviyesi geçersiz.',
  'No trained model is active.': 'Etkin bir eğitilmiş model yok.',
  'Prediction failed. No record changes were saved.': 'Tahmin oluşturulamadı. Kayıt değişiklikleri kaydedilmedi.',
  'Actual result must be 0 or 1.': 'Gerçekleşen sonuç için bir seçenek seçin.',
  'Send an object containing only supported input fields.': 'Formda yalnızca desteklenen alanları kullanın.',
  'Provide an order reference of up to 96 characters.': 'En fazla 96 karakterlik bir sipariş numarası girin.',
  'Provide a local order date and time without a timezone.': 'Siparişin yerel tarihini ve saatini girin.',
  'Enter a three-letter currency code for the estimated loss.': 'Tahmini kayıp için üç harfli para birimi kodu girin.',
  'Currency requires an estimated loss.': 'Para birimi girdiğinizde tahmini kaybı da belirtin.',
  'The request could not be completed.': 'İşlem tamamlanamadı.',
};

export const count = value => value == null ? '—' : Number(value).toLocaleString('tr-TR');
export const decimal = (value, digits = 2) => value == null ? '—' : Number(value).toLocaleString(
  'tr-TR', { minimumFractionDigits: digits, maximumFractionDigits: digits },
);
export const percent = value => value == null ? '—' : Number(value).toLocaleString(
  'tr-TR', { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 },
);
export const dateLabel = (value, time = false) => time
  ? new Date(value).toLocaleString('tr-TR')
  : new Date(value).toLocaleDateString('tr-TR');
export const title = name => labels[name] ?? name.replaceAll('_', ' ');
export const riskLabel = level => risks[level] ?? level ?? '—';
const regionNames = new Intl.DisplayNames('tr-TR', { type: 'region' });
export function categoryLabel(field, value) {
  const code = field === 'order_country' ? countries[value] : undefined;
  return code ? regionNames.of(code) : categories[field]?.[value.trim()] ?? value;
}

function errorLabel(message = '', status) {
  if (Object.hasOwn(messages, message)) return messages[message];
  const invalid = /^Invalid (\w+)\. Expected (.+) and up to (\d+) decimal places\.$/.exec(message);
  if (invalid) return title(invalid[1]) + ' geçersiz. Aralık ' + invalid[2] + ', en fazla ' + invalid[3] + ' ondalık basamak.';
  const unsupported = /^Unsupported (\w+)\./.exec(message);
  if (unsupported) return title(unsupported[1]) + ' için listeden geçerli bir seçenek seçin.';
  if (message.startsWith('Invalid date filter:')) return 'Tarih filtresi geçersiz.';
  return 'İşlem tamamlanamadı (HTTP ' + status + ').';
}
