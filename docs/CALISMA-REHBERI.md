# Çalışma rehberi

Kodu bu sırayla incele. Her bölümde önce dosyayı oku, sonra soruları dosyaya bakmadan cevapla. Cevaplar: [CEVAPLAR.md](CEVAPLAR.md). Model denemeleri: [DENEYLER.md](DENEYLER.md). SQL alıştırmaları: [SQL-PRATIK.md](SQL-PRATIK.md).

| # | Konu | Dosyalar |
|---|---|---|
| 1 | Veriyi alma ve yükleme | `krediradar/download.py`, `krediradar/load.py` |
| 2 | Temizleme (staging) | `models/staging/` |
| 3 | Analize hazır tablolar (marts) | `models/marts/` |
| 4 | Veri kontrolü | `staging.yml`, `marts.yml`, `krediradar/check.py` |
| 5 | Model eğitimi ve sınav | `config.py`, `data.py`, `transforms.py`, `train.py` |
| 6 | Puanlama ve API | `score.py`, `explain.py`, `api.py`, `static/index.html` |
| 7 | İzleme | `monitor.py` |
| 8 | Akış ve yayın | `pipeline.py`, `dags/`, `Dockerfile`, `docker-compose.yml`, `ci.yml` |
| 9 | Testler | `tests/` |

## Sorular

**1. Yükleme**
- Ham veri neden metin olarak yükleniyor?
- Yükleme iki kez çalışırsa satırlar neden çoğalmıyor?

**2. Staging**
- `'19' ||` eklemeseydik 1911 doğumlu müşteriye ne olurdu?
- `VYBER` değeri nedir, neden `debit` sayıldı?

**3. Marts**
- `loan_features` içinde `<` yerine `<=` yazsaydık ne değişirdi?
- `dim_accounts` neden önce grupluyor, sonra birleştiriyor?
- Son bakiye neden "son işlemin bakiyesi" olarak alınmıyor? `lag()` ne işe yarıyor?
- `left join` yerine `inner join` olsaydı hangi krediler kaybolabilirdi?

**4. Kontrol**
- dbt testleri varken `check.py` neden var?

**5. Model**
- Veri neden rastgele değil, zamana göre ayrıldı?
- Doğruluk oranı (accuracy) neden yanıltır? Herkese "sorunsuz" deseydik yüzde kaç olurdu?
- PR-AUC, precision ve recall ne demek? 41, 21 ve 26 sayılarıyla hesapla.
- Eşik neden sınav verisinden seçilmedi?
- Aralık (0,58-0,87) neden bu kadar geniş?
- 1998 kredileri neden sınava girmedi?

**6. API**
- Aynı özelliği SQL ve API ayrı ayrı hesaplarsa ne tür bir hata çıkar? Hangi test bunu yakalıyor?
- `signed_log` neden ayrı dosyada? (Önce `train.py` içindeydi ve kaydedilen model açılamadı.)

**7. İzleme**
- PSI neyi ölçer? Hesap yaşı neden kaydı?
- Kayma görünce hemen yeniden eğitmeli miyiz?

**8. Akış**
- Bir adım hata verirse ne olur?
- Neden aynı anda tek akış çalışıyor?
- Günlük akışta model neden yeniden eğitilmiyor?

## Kendin dene
1. `loan_features.sql` içinde `<` işaretini `<=` yap, `dbt build` ve `krediradar.check` çalıştır. Hangisi yakaladı? Geri al.
2. `REVIEW_SHARE` değerini 0,10 ve 0,30 yap. Precision ve recall nasıl değişti? Geri al.
3. A, B, C ve D durumlarında kaçar kredi olduğunu SQL ile bul.
