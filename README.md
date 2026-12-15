# MAR | Sevkiyat gecikme riski analizi

MAR, tarihsel sipariş kalemlerini analiz eder ve yeni siparişler için gecikme olasılığını hesaplar. Kullanıcı, tahmin geçmişini inceleyebilir ve gerçekleşen teslimat sonucunu kaydedebilir.

[Medium makalesi — MAR ile tedarik zincirinde gecikme riski tahmini](https://medium.com/@s.kanjjo/mar-makine-%C3%B6%C4%9Frenmesi-ile-tedarik-zincirinde-gecikme-riski-tahmini-76b9096de369)

## Docker ile çalıştırma

Docker Desktop veya Linux konteynerlerini destekleyen Docker Engine ve Docker Compose gerekir. İlk kurulum için internet bağlantısı gereklidir.

```bash
git clone https://github.com/skanjjo/MAR.git
cd MAR
docker compose up --build -d
```

Proje klasöründe yalnızca son komut yeterlidir. İlk açılışta MAR, [DataCo v5](https://doi.org/10.17632/8gx2fvg2k6.5) dosyasını (yaklaşık 96 MB) geçici bir dizine indirir ve SHA-256 özetini doğrular. İşlenmiş veriyi ve kalite raporunu oluşturur, kayıtları PostgreSQL’e aktarır ve modelleri eğitir. Sonraki açılışlarda hazır veriler ve uyumlu model yeniden kullanılır.

İlk hazırlık birkaç dakika sürebilir. İlerlemeyi görmek için ikinci bir terminalde `docker compose logs -f backend` çalıştırılabilir. `docker compose ps` çıktısında üç servis de `healthy` olduğunda arayüz hazırdır.

**Elle kurulum seçeneği**

Mendeley’e erişilemiyorsa veri kümesindeki `DataCoSupplyChainDataset.csv` dosyasını `data/raw/` dizinine yerleştirip aynı başlatma komutunu çalıştırın. MAR yerel dosya varsa indirme adımını atlar.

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
