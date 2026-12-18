# KrediRadar

[![CI](https://github.com/alitopraktug/krediradar/actions/workflows/ci.yml/badge.svg)](https://github.com/alitopraktug/krediradar/actions)

> **In English:** A credit-risk data pipeline on real, anonymised bank data (PKDD'99 Berka: 4,500 accounts, 1,056,320 transactions, 682 loans). Raw files go through DuckDB and dbt (28 data tests) into a model, a score file, an API and a dashboard, with Airflow and Docker. On the 1997 hold-out year, reviewing 41 of 196 loans catches 21 of 26 problem loans; PR-AUC 0.74 against 0.39 for a single-ratio baseline.

Banka, krediyi vermeden önce hesap hareketlerine bakarak ödeme sorunu riskini görebilir mi? KrediRadar bu soruyu gerçek banka verisiyle, ham dosyadan risk puanı API'sine kadar uçtan uca yanıtlar.

**Veri:** PKDD'99 Berka seti. Bir Çek bankasının 1993-1998 arası kimliksizleştirilmiş kayıtları: 4.500 hesap, 1.056.320 işlem, 682 kredi. [Veri tanımı](https://web.archive.org/web/2020/https://sorry.vse.cz/~berka/challenge/pkdd1999/berka.htm)

## Sonuç

Model 1993-1996 kredileriyle eğitildi ve 1997 kredilerinde sınandı. Sınav sonucuna bakarak hiçbir ayar yapılmadı.

> Sınav üç kez çalıştırıldı: ilk modelde, "son bakiye" hatası düzeltilince ve yeni kolonlar eklenince. Yeni model bir öncekine göre daha az dosyayla bir kredi fazla buluyor (45'te 20 yerine 41'de 21), ama PR-AUC'si 0,753'ten 0,736'ya indi. Bu farklar küçük veri yüzünden kesin değil. Ayrıntılar: [denemeler](docs/DENEYLER.md)

| 1997 sınavı: 196 kredi, 26'sı sorunlu | Değer |
|---|---|
| İncelemeye ayrılan kredi | 41 |
| Yakalanan sorunlu kredi | 26'nın 21'i (%81) |
| Ayrılanların gerçekten sorunlu olanı | %51 |
| PR-AUC | 0,74 (%95 aralık: 0,58-0,87) |
| Yalnızca "taksit / gelir" oranıyla PR-AUC | 0,39 |
| Rastgele sıralamada PR-AUC | 0,13 |

**Banka için anlamı:** Kredilerin yaklaşık beşte birini elle incelemek, sorunluların beşte dördünü gösterir. Model karar vermez, hangi dosyaya önce bakılacağını söyler.

**En açık işaret:** 1993-1997 arasında kredi almadan önce bakiyesi eksiye düşen 23 hesabın 23'ü de sorun yaşadı. Diğerlerinde oran %9,8.

Bankaya anlatır gibi 5 sayfalık özet: [sunum](docs/sunum.pdf)

## Ekran

`http://localhost:8000` adresinde üç bölüm var:

- **İnceleme listesi:** Riske göre sıralı krediler, her puanın nedeni ve krediden önceki bakiye grafiği
- **Yeni başvuru:** Değerleri değiştirip puanın nasıl oynadığını görme
- **Model:** 1997 sınavının sonucu ve veri kayması

Aynı liste `data/reports/scores.csv` dosyasında da var; Türkçe Excel ile doğrudan açılır. Risk puanı sıralama içindir, sorun yaşama olasılığı değildir.

## Mimari

```text
.asc dosyaları → DuckDB raw → dbt staging → dbt marts → model → puan dosyası, API ve ekran
                                  └ 28 veri testi        └ kontrol  └ veri kayması raporu
```

| Karar | Neden |
|---|---|
| Ham veri metin olarak yüklenir | Hatalı bir değer yüklemeyi durdurmaz, dönüşüm SQL'de görünür |
| Özellikler yalnızca kredi gününden önceki işlemlerden gelir | Aksi hâlde model geleceği görür |
| Eğitim ve sınav zamana göre ayrılır | Gerçekte de model geçmişten öğrenip geleceği puanlar |
| Karmaşık model ancak 0,02 PR-AUC fark atarsa seçilir | Yakınsa açıklaması kolay olan kalır |
| Cinsiyet, yaş ve bölge kullanılmaz | Kredi kararında ayrımcılığa yol açabilir |
| Son bakiye, hareketlerin toplamından bulunur | Aynı gündeki işlemlerin sırası veride yok |
| API veriyi açılışta bir kez okur | Günlük akış veritabanına yazarken ekran çalışmaya devam eder |
| `krediradar.check` SQL sonucunu Python ile ayrıca hesaplar | Testlerin göremediği mantık hatasını yakalar |

## Veri kayması

1998 kredileri eğitim dönemiyle karşılaştırıldı. Hesap yaşı (PSI 0,31) ve işlem sayısı (0,26) belirgin, son 90 günün ortalama bakiyesi (0,11) orta düzeyde kaymış; diğerlerinde kayma düşük. Nedeni veri setinin 1993'te başlaması: yıllar geçtikçe hesaplar yaşlanıyor.

## Sınırlar

- Sınavda yalnızca 26 sorunlu kredi var. Aralıkların geniş olması bundan.
- 682 kredinin 448'i hâlâ sürüyor. Sorunsuz görünen bir kredi sonradan bozulabilir; burada "sorunsuz" sayıldı.
- Kredi durumu 1998 sonundaki hâliyle biliniyor. 1997 başında eğitilen gerçek bir model bu bilginin bir kısmına sahip olmazdı, yani sonuç biraz iyimser olabilir.
- 1998 kredilerinin sonucu henüz belli olmadığı için sınava katılmadı.
- Yalnızca verilmiş krediler var; reddedilen başvurular bilinmiyor.
- Veri 1990'lardan. Model bugünkü bir bankada kullanılamaz.

## Çalıştırma (Windows, PowerShell)

Python 3.13 veya 3.14 gerekir.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m krediradar.download
.venv\Scripts\python -m krediradar.pipeline --train
.venv\Scripts\python -m uvicorn krediradar.api:app
```

Ekran: `http://localhost:8000`. API belgesi: `http://localhost:8000/docs`. Akış yeniden çalışınca yeni sonucu görmek için API'yi yeniden başlat. Testler: `.venv\Scripts\python -m pytest`.

Deney kayıtları için: `.venv\Scripts\mlflow ui --backend-store-uri sqlite:///data/mlflow.db`

## Docker ve Airflow

```sh
docker compose run --rm pipeline
docker compose up api
docker compose up airflow
```

Airflow'daki `krediradar_daily` akışı `krediradar/pipeline.py` ile aynı adımları her gün çalıştırır. Model eğitimi bu akışta yoktur; bilerek elle başlatılır.

> Docker ve Airflow, her gönderimde GitHub Actions üzerinde uydurma veriyle çalıştırılır. Airflow akışı orada bir kez elle başlatılır; günlük zamanlama ve web arayüzü denenmedi.
