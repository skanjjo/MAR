# MAR | Uçtan uca iş akışı

## Docker servislerinin başlatılması

```mermaid
flowchart TD
    A[Docker Compose] --> B[(PostgreSQL 17)]
    B -->|Sağlık kontrolü başarılı| C[Veritabanı şemasını güncelle]
    C --> D{İşlenmiş veri ve kalite raporu hazır mı?}
    D -->|Hayır| R{Yerel ham CSV var mı?}
    R -->|Hayır| T[DataCo v5 dosyasını indir ve SHA-256 özetini doğrula]
    R -->|Evet| E
    T --> E[Ham CSV dosyasını temizle ve kalite raporunu oluştur]
    D -->|Evet| F{Model ve veri uyumlu mu?}
    E --> F
    F -->|Hayır| G[Tarihsel kayıtları PostgreSQL ortamına aktar]
    G --> H[Modelleri eğit ve seçilen modeli kaydet]
    H --> I[Veri aktarımını kontrol et ve aktif modeli kaydet]
    F -->|Evet| I
    I --> J[Flask uygulamasını Gunicorn ile başlat]
    J -->|API sağlık kontrolü başarılı| K[Nginx üzerinden React arayüzünü sun]
```

## Siparişten gerçekleşen sonuca

```mermaid
sequenceDiagram
    actor U as Kullanıcı
    participant R as React
    participant N as Nginx
    participant F as Flask
    participant M as Aktif model
    participant P as PostgreSQL
    U->>R: Sipariş bilgilerini girer
    R->>N: POST /api/records
    N->>F: İsteği iletir
    F->>P: Aktif modeli sorgular
    P-->>F: Model bilgileri ve karar eşiği
    F->>F: Girdileri doğrular
    alt Geçerli sipariş
        F->>M: Hazırlanan özellikler
        M-->>F: Gecikme olasılığı
        F->>F: Risk seviyesini ve varsa beklenen kaybı hesaplar
        F->>P: Siparişi ve tahmini birlikte kaydeder
        P-->>F: Kayıt onayı
        F-->>N: 201 ve tahmin sonucu
        N-->>R: JSON yanıtı
        R-->>U: Risk sonucunu gösterir
        opt Teslimat sonucu bilindiğinde
            U->>R: Gerçekleşen sonucu girer
            R->>N: PATCH /api/records/{id}/outcome
            N->>F: Sonucu iletir
            F->>P: Sonucu ve kayıt zamanını günceller
            F-->>N: Güncellenen kayıt
            N-->>R: JSON yanıtı
        end
        R->>N: GET /api/dashboard ve GET /api/records
        N->>F: Sorguları iletir
        F->>P: Özet bilgileri ve kayıtları okur
        P-->>F: Sorgu sonuçları
        F-->>N: JSON yanıtları
        N-->>R: Güncel veriler
        R-->>U: Paneli ve tabloyu yeniler
    else Geçersiz girdi
        F-->>N: Doğrulama hatası
        N-->>R: Hata yanıtı
        R-->>U: Hata mesajını gösterir
    end
```
