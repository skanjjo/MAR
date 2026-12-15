# MAR | Sevkiyat gecikme riski analizi

MAR, tarihsel sipariş kalemlerini analiz eder ve yeni siparişler için gecikme olasılığını hesaplar. Kullanıcı, tahmin geçmişini inceleyebilir ve gerçekleşen teslimat sonucunu kaydedebilir.

[Medium makalesi — MAR ile tedarik zincirinde gecikme riski tahmini](https://medium.com/@s.kanjjo/mar-makine-%C3%B6%C4%9Frenmesi-ile-tedarik-zincirinde-gecikme-riski-tahmini-76b9096de369)

## Docker ile çalıştırma

Docker Compose ve Linux konteynerlerini destekleyen bir Docker ortamı gerekir. Komutlar `compose.yaml` dosyasının bulunduğu dizinde çalıştırılır.

İşlenmiş veri (`data/processed/delivery.csv`), kalite raporu (`reports/quality.json`) ve eğitilmiş model (`models/`) mevcutsa uygulama aşağıdaki komutlarla başlatılır.

Kaynak koddan ilk kurulumda işlenmiş veri bulunmuyorsa [DataCo veri kümesinden](https://doi.org/10.17632/8gx2fvg2k6.5) indirilen `DataCoSupplyChainDataset.csv` dosyası başlatmadan önce `data/raw/` dizinine yerleştirilir.

```bash
docker compose up --build -d
docker compose ps
```

PostgreSQL hazır olduğunda backend veritabanı şemasını günceller. İşlenmiş veri eksikse ham CSV dosyasını işler. Uyumlu bir model bulunamazsa eğitim sürecini başlatır. API sağlık kontrolünden sonra Nginx arayüzü sunar.

- [MAR arayüzü](http://127.0.0.1:8180/)
- [Swagger API belgeleri](http://127.0.0.1:8180/apidocs/)
- [Veritabanı bağlantı kontrolü](http://127.0.0.1:8180/api/health)
- [Postman koleksiyonu](docs/MAR.postman_collection.json)
- [Uçtan uca iş akışı](docs/is-akisi.md)

Servisler `docker compose down` komutuyla durdurulur. PostgreSQL kayıtları `mar_lite_db` adlı kalıcı birimde saklanır.

## Proje yapısı

| Dizin | İçerik |
| --- | --- |
| `backend/` | Flask API, iş kuralları, SQLAlchemy modelleri, şema güncellemeleri ve testler |
| `frontend/` | React arayüzü ve Nginx yapılandırması |
| `training/` | Veri hazırlama, analiz, model eğitimi ve değerlendirme |
| `data/` | Ham ve işlenmiş veri dizinleri |
| `models/` | Eğitilmiş model ve sürüm bilgileri |
| `reports/` | Veri kalitesi ölçümleri |
| `docs/` | İş akışı ve Postman koleksiyonu |

## Veri kaynağı

Fabian Constante, Fernando Silva ve António Pereira (2019). [DataCo SMART Supply Chain for Big Data Analysis](https://doi.org/10.17632/8gx2fvg2k6.5), Mendeley Data, sürüm 5. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

İşlenmiş veri 65.752 siparişe ait 180.519 kalem içerir. Kaynak sütunlar seçilip yeniden adlandırılmış, tarihler dönüştürülmüş ve iptal edilen kalemlerin sonuçları boş bırakılmıştır. Bu kalemler gecikme oranına ve model eğitimine dahil edilmez.
