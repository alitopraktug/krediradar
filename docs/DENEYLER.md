# Daha doğru tahmin için denemeler

**Kural:** Bütün denemeler yalnızca 1993-1996 kredileriyle yapıldı (328 kredi, 46 sorunlu). 1997 sınavına seçim bittikten sonra bakıldı ve sonuç beğenilmese de ayar değiştirilmedi.

Bir fikrin kabul edilmesi için iki koşul vardı:
1. 10 kez tekrarlanan 5 parçalı çapraz doğrulamada PR-AUC en az 0,02 artmalı.
2. Geçmişten geleceğe iki denemede de (1995 ve 1996) artmalı.

## Araştırmalardan alınanlar

| Kaynak | Ne diyor? | Burada ne yapıldı? |
|---|---|---|
| [Yao ve ark. 2017](https://arxiv.org/abs/1707.00757) | Şirketlerin hesap hareketleri, mali tablolardan daha iyi tahmin verdi. Dönem değişimi, dalgalanma ve limit aşımı kullanıldı | Son 90 gün, dalgalanma ve değişim kolonları denendi |
| [Lessmann ve ark. 2015](https://econpapers.repec.org/RePEc:eee:ejores:v:247:y:2015:i:1:p:124-136) | Yeni yöntemler yalnızca lojistik regresyonla değil, random forest ile de karşılaştırılmalı | İkisi de karşılaştırmada tutuldu |
| [van den Goorbergh ve ark. 2022](https://arxiv.org/abs/2202.09101) | Lojistik regresyonda SMOTE gibi dengelemeler sıralamayı iyileştirmedi, olasılıkları bozdu | SMOTE kullanılmadı; sınıf ağırlığı denendi ve kötü çıktı |

## Sonuçlar

Başlangıç: random forest, 12 kolon, PR-AUC 0,600.

| Denenen | PR-AUC | 1995 / 1996 | Karar |
|---|---|---|---|
| Başlangıç | 0,600 | 0,459 / 0,388 | |
| Dalgalanma | 0,602 | 0,560 / 0,459 | Fark küçük |
| Gelir değişimi | 0,601 | 0,457 / 0,416 | Fark küçük |
| Sabit gider yükü | 0,597 | 0,446 / 0,420 | Fark yok |
| Düşük bakiyeli gün oranı | 0,579 | 0,386 / 0,370 | Kötüleştirdi |
| Son 90 gün bakiyesi ve faizi | 0,637 | 0,548 / 0,472 | Alındı |
| Bakiye / taksit | 0,645 | 0,485 / 0,466 | Alındı |
| Sınıf ağırlığı | 0,534 | 0,346 / 0,305 | Kötüleştirdi |
| Gradient boosting | 0,577 | 0,287 / 0,411 | Kötüleştirdi |
| **Alınan iki grup + extra trees** | **0,662** | **0,592 / 0,512** | **Seçildi** |

Extra trees, random forest gibi birçok karar ağacının ortalamasıdır. Bölme noktalarını rastgele seçtiği için küçük veride ezberlemeye daha az eğilimlidir.

## 1997 sınavı

| | Önceki model | Yeni model |
|---|---|---|
| İncelemeye ayrılan | 45 | **41** |
| Yakalanan (26 içinden) | 20 | **21** |
| Precision | %44 | **%51** |
| Recall | %77 | **%81** |
| PR-AUC | **0,753** | 0,736 |
| ROC-AUC | 0,923 | 0,924 |
| En riskli 20 dosyada yakalanan | **15** | 13 |

**Dürüst yorum:** Kullanılan sınırda yeni model daha az dosyayla bir kredi fazla buluyor. Sıralamanın en başında ise biraz daha kötü. 26 sorunlu krediyle bu farkların hiçbiri kesin değildir; "yeni model kanıtlanmış biçimde daha iyi" denemez.

Ayrıca çok sayıda fikirden en iyisi seçildiği için 0,662 de biraz iyimserdir.

## Bilerek kullanılmayanlar

- **Hesabın ikinci kullanıcısı, kart ve düzenli ödeme emri:** İkinci kullanıcının ve ödeme emrinin tarihi veride yok. Krediden sonra eklenmiş olabilir; model geleceği görmüş olurdu.
- **Emekli maaşı, yaş, cinsiyet, bölge:** Ayrımcılığa yol açabilir.

## Daha iyisi için ne gerekir?

Yöntemden çok **veri**: daha fazla sorunlu kredi, gelir ve meslek bilgisi, kredi bürosu geçmişi, reddedilen başvurular. Bu veride yöntem değiştirmek artık küçük ve belirsiz farklar getiriyor.
