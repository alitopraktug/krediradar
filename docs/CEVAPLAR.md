# Çalışma rehberinin cevapları

Önce [rehberdeki](CALISMA-REHBERI.md) soruları kendin cevapla, sonra buraya bak.

## 1. Yükleme
**Ham veri neden metin olarak yükleniyor?** Tipi yükleme sırasında tahmin ettirirsek `'?'` gibi bir değer yüklemeyi bozabilir, `0` ile başlayan kodlar kısalabilir. Metin olarak alınca hiçbir şey kaybolmaz; dönüşüm SQL'de açıkça görünür.

**İki kez çalışırsa satırlar neden çoğalmıyor?** `create or replace table` tabloyu baştan yazar. Aynı işi tekrar çalıştırınca aynı sonucu vermeye *idempotent* olmak denir. Hata sonrası akışı baştan başlatabilmek için gerekir.

**İndirme neden `.part` adıyla başlıyor?** İnternet yarıda kesilirse eksik dosya gerçek adı almaz. Yoksa kod bir sonraki sefer onu tamam sanırdı.

## 2. Staging
**`'19' ||` olmasaydı?** DuckDB iki haneli `11` yılını 2011 sayar (`75` ise 1975 olur). 1911 doğumlu müşteri 2011 doğumlu görünürdü. Hata vermediği için fark etmesi zordur.

**`VYBER` nedir?** Belgede `type` için yalnızca giriş (`PRIJEM`) ve çıkış (`VYDAJ`) yazıyor. Veride 16.666 satırda nakit çekim anlamına gelen `VYBER` de var. Para çıkışı olduğu için `debit` sayıldı.

## 3. Marts
**`<` yerine `<=` olsaydı?** Kredi günündeki işlemler de girerdi. 122 kredide o gün işlem var ve bazıları kredinin kendisiyle ilgili olabilir. Model karar anında bilinmeyen bilgiyi görmüş olurdu. Buna *data leakage* (veri sızıntısı) denir.

**`dim_accounts` neden önce grupluyor?** 869 hesabın iki kullanıcısı var. Doğrudan join 4.500 hesap yerine 5.369 satır üretirdi.

**`lag()` ne işe yarıyor?** Aynı hesabın önceki ayını getirir.

**`left join` yerine `inner join`?** Krediden önce hiç işlemi olmayan kredi tablodan kaybolurdu. Bu veride öyle kredi yok, ama yeni veride olabilir.

**Son bakiye neden toplamla bulunuyor?** Aynı gün birkaç işlem olunca hangisinin son olduğu veride yazmıyor. İlk sürüm en büyük `trans_id`'yi seçiyordu ve 682 kredinin 157'sinde yanlış bakiyeyi alıyordu. Hesaplar sıfırdan başladığı için bütün hareketlerin toplamı doğru bakiyeyi verir.

**`check.py` bu hatayı neden yakalamadı?** Python tarafı da aynı yanlış varsayımı yapıyordu. İki ayrı kod aynı varsayımı paylaşırsa birbirini doğrular. Hata, toplamı bankanın yazdığı bakiyeyle karşılaştırınca çıktı; `check.py` artık bunu yapıyor.

## 4. Kontrol
**dbt testleri varken `check.py` neden var?** dbt testleri "boş mu, tekrar ediyor mu?" diye bakar. Para yönü ters hesaplansa bu testler geçerdi. `check.py` aynı sonucu Python ile baştan hesaplar ve karşılaştırır.

## 5. Model
**Neden zamana göre ayrıldı?** Gerçekte model geçmişten öğrenip gelecekteki krediyi puanlar. Rastgele ayırsaydık 1997 kredilerinden öğrenip 1995'i tahmin edebilirdi.

**Accuracy neden yanıltır?** 1997'de 196 kredinin 170'i sorunsuz. Herkese "sorunsuz" diyen kural **%86,7** doğru olur ama tek sorunlu krediyi bulamaz. Bizim modelin accuracy'si **%87,2**, yani neredeyse aynı. Oysa model 26 sorunlu kredinin 21'ini buluyor, kural hiçbirini.

**41, 21 ve 26 ile hesap:**
- Precision = 21 / 41 = %51. "Ayırdıklarımın ne kadarı gerçekten sorunlu?"
- Recall = 21 / 26 = %81. "Sorunluların ne kadarını buldum?"
- PR-AUC bütün eşiklerde precision ve recall dengesini özetler. Rastgele sıralamada yaklaşık sorunlu oranına (0,13) eşittir; bizde 0,74.

**Eşik neden sınavdan seçilmedi?** Sınava bakıp en iyi eşiği seçseydik sonuç olduğundan iyi görünürdü. Eşik, eğitim verisinde modelin görmediği parçalardaki tahminlerden geldi.

**Neden extra trees?** Çapraz doğrulamada PR-AUC 0,655; random forest 0,642, lojistik regresyon 0,628. Önceden konan 0,02 farkını geçti. Geçmeseydi açıklaması kolay olan lojistik regresyon kalacaktı.

**Yeni model gerçekten daha iyi mi?** Eğitim verisindeki denemelerde evet. 1997 sınavında 45 yerine 41 dosyayla 20 yerine 21 sorunlu kredi buldu, ama PR-AUC 0,753'ten 0,736'ya indi. 26 sorunlu krediyle bu fark kesin değil. Ayrıntılar: [DENEYLER.md](DENEYLER.md)

**Aralık neden geniş?** Sınavda yalnızca 26 sorunlu kredi var. Birkaç kredinin yer değiştirmesi sonucu çok oynatır. Aralık, sınav kümesinden 2.000 kez tekrarlı örnek alınarak (*bootstrap*) bulundu.

**1998 neden sınavda yok?** 158 krediden yalnızca 4'ü sorunlu görünüyor, çünkü çoğunun sonucu belli olmamış. Sınava katsaydık modelin doğru uyarıları "yanlış" sayılabilirdi.

**Sürmekte olan krediyi (C) "iyi" saymanın sakıncası?** Sonradan bozulabilir. Yani bazı etiketler yanlış olabilir. README'de sınır olarak yazıyor.

## 6. API
**SQL ve API özelliği ayrı hesaplarsa?** Model eğitimde başka, kullanımda başka değer görür ve sessizce yanlış puan verir. Buna *training-serving skew* denir. `test_posted_values_give_the_same_score_as_the_stored_loan` aynı krediyi iki yoldan puanlatıp karşılaştırır.

**`signed_log` neden ayrı dosyada?** Kaydedilen model, fonksiyonun kendisini değil modül adını saklar. `train.py` doğrudan çalışınca adı `__main__` olur ve başka programda bulunamaz.

**Puanın nedeni nasıl bulunuyor?** Her değer tek tek eğitimdeki ortancayla değiştirilir ve puanın ne kadar oynadığına bakılır. Oranlar da yeniden hesaplanır. Modelin nasıl davrandığını gösterir, kredinin neden bozulduğunu kanıtlamaz.

**API veriyi neden açılışta okuyor?** Günlük akış DuckDB'ye yazarken dosya kilitlenir. Her istekte okusaydı o sırada hata verirdi. Bedeli, yeni veri için API'yi yeniden başlatmak.

## 7. İzleme
**PSI neyi ölçer?** Bir kolonun eğitimdeki dağılımı ile yeni dağılımı arasındaki farkı. 0,10 altı düşük, 0,25 üstü yüksek sayılır; bunlar yaygın kullanılan sınırlar, kesin kural değil.

**Hesap yaşı neden kaydı?** Veri 1993'te başlıyor. 1998'de kredi alanların hesabı doğal olarak daha eski olabiliyor.

**Kayma görünce hemen yeniden eğitmeli mi?** Hayır. Önce nedenine ve modelin başarısına bakılır. Burada kayan iki kolonun modele etkisi küçük. Yeni kredilerin sonucu belli olmadan yeniden eğitecek doğru etiket de yok.

## 8. Akış
**Bir adım hata verirse?** Akış durur, sonraki adımlar çalışmaz. Bozuk veriyle puan üretilmez.

**Neden aynı anda tek akış?** DuckDB dosyasına aynı anda yalnızca bir süreç yazabilir. Airflow'da bunu `max_active_runs=1` sağlar.

**Model neden her gün eğitilmiyor?** Kredinin sonucu aylar sonra belli olur, her gün yeni etiket gelmez. Ayrıca yeni modelin sonucuna bir insan bakmadan kullanıma girmesi istenmez.

## 9. "Kendin dene" sonuçları
**`REVIEW_SHARE` değişince (1997 sınavı):**

| Değer | Ayrılan | Yakalanan | Precision | Recall |
|---|---|---|---|---|
| 0,10 | 29 | 18 | %62 | %69 |
| 0,20 | 41 | 21 | %51 | %81 |
| 0,30 | 58 | 23 | %40 | %88 |

Daha çok dosya incelemek daha çok sorunlu kredi buluyor, ama her yeni dosyanın getirisi azalıyor. Yine de değeri bu tabloya bakarak değiştirmek, eşiği sınavdan seçmek olur.

**A, B, C, D sayıları:** 203, 31, 403, 45. Sonuçlanmış kredi (A + B) 234.

## Büyük şirkette farklı ne olurdu?
- DuckDB yerine Snowflake, BigQuery veya Databricks gibi paylaşılan bir veri ambarı
- Her gün tabloyu baştan yazmak yerine yalnızca yeni kayıtları eklemek
- Kişisel veriler için erişim yetkisi ve kayıt tutma (KVKK)
- Model sürümlerini onaylayan bir süreç ve API'de kimlik doğrulama

Bunlar bu projede **yok**. Sorulursa eksik olduğunu ve nasıl ekleyeceğini söyle.
