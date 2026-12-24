# Eğitmen notu — SparkML 101

Cemal için hazırlık ve anlatım rehberi. scikit-learn bildiğin varsayılır.

## Tek cümlede fark

scikit-learn bellekteki bir **matrisi** işler. SparkML bir **DataFrame** alıp yeni bir DataFrame döndürür; bu demodaki her adım **sütun ekler**. Özellikler de `features` adlı tek bir vektör sütununda durur.

Gerisi iki kavram:

- **Estimator:** `fit(df)` → model döndürür. `StringIndexer`, `Imputer`, `LogisticRegression`, `Pipeline`, `CrossValidator`.
- **Transformer:** `transform(df)` → yeni bir DataFrame döndürür; bu demodakiler sütun ekler. `VectorAssembler` ve `fit` sonucu çıkan bütün modeller.

scikit-learn'de `fit` nesnenin kendisini değiştirir. SparkML'de `fit` **yeni nesne** döndürür: `model = pipeline.fit(train)` yazmazsan sonuç kaybolur.

"SparkML" resmî bir ad değil; Spark MLlib'in DataFrame tabanlı API'sidir (`pyspark.ml`). Eski RDD tabanlı `pyspark.mllib` bakım modundadır, internette gördüğün eski örneklerde o çıkabilir.

## Kavram çeviri tablosu

| scikit-learn | SparkML | Fark |
|---|---|---|
| pandas DataFrame | Spark DataFrame | Lazy ve partition'lı; index yok, satır sırası garanti değil |
| `X`, `y` | `featuresCol`, `labelCol` | Tek DataFrame, sütunlar adıyla verilir |
| `train_test_split(stratify=y)` | `randomSplit([0.8, 0.2], seed)` | Oran yaklaşıktır, stratify yoktur |
| `ColumnTransformer` | `inputCols`/`outputCols` + `VectorAssembler` | Her adım kendi sütununu seçer, sonda birleştirilir |
| `SimpleImputer` | `Imputer` | Yalnız sayısal; medyan yaklaşık hesaplanır |
| `OneHotEncoder` | `StringIndexer` + `OneHotEncoder` | Metin önce indekse çevrilir |
| `handle_unknown="ignore"` | `StringIndexer(handleInvalid="keep")` + `OneHotEncoder(dropLast=True)` | `keep` bilinmeyene son indeksi verir; sıfır vektörünü `dropLast=True` (varsayılan) üretir |
| `StandardScaler` | `StandardScaler` | Vektörün tamamına uygulanır; varsayılan `withMean=False` |
| `Pipeline` | `Pipeline` → `PipelineModel` | Eğitilmemiş ve eğitilmiş hali ayrı sınıf |
| `LogisticRegression(C=1.0)` | `LogisticRegression(regParam=0.0)` | `C` büyüdükçe, `regParam` küçüldükçe ceza azalır |
| `predict`, `predict_proba` | `transform` | `prediction`, `probability`, `rawPrediction` sütunları gelir |
| `roc_auc_score` | `BinaryClassificationEvaluator` | Varsayılan `areaUnderROC`; `rawPrediction` kullanır |
| `GridSearchCV` | `ParamGridBuilder` + `CrossValidator` | `best_estimator_` yerine `bestModel` |
| `n_jobs=-1` | `parallelism` ve partition sayısı | İlki aynı anda eğitilen model, ikincisi model içi paralellik |
| `class_weight="balanced"` | `weightCol` | Ağırlık sütununu sen hesaplarsın |
| `joblib.dump` / `load` | `model.write().overwrite().save()` / `PipelineModel.load()` | Pickle değil; Parquet ve JSON klasörü |

XGBoost: SparkML'in kendi karşılığı `GBTClassifier`'dır. XGBoost'un kendisini Spark'ta kullanmak için `xgboost.spark.SparkXGBClassifier` var; aynı `Pipeline` içine girer. Demo imajında kurulu değil.

## Sık düşülen 5 tuzak

1. **`VectorAssembler` null görünce patlar.** Varsayılan `handleInvalid="error"`. Hata `transform` satırında değil, sonraki **action'da** çıkar; öğrenci yanlış satıra bakar. `"skip"` satırı sessizce atar, skorlamada sipariş kaybolur. Doğrusu `Imputer` ya da bilinçli filtre. Notebook 2.5 bunu canlı gösterir.
2. **`StringIndexer` görmediği kategoride hata verir.** Eğitimde sorun çıkmaz, üretimde ilk yeni kategoride `Unseen label` ile düşer. `handleInvalid="keep"` bilinmeyene son indeksi verir; sonraki `OneHotEncoder(dropLast=True)` son indeksi attığı için sonuç tümü sıfır vektör olur. Bölüm 5'teki `drone` siparişi bunun örneği.
3. **`randomSplit` için `seed` tek başına yetmez.** Aynı seed, farklı partition düzeninde farklı bölme verir. Bu veride `repartition(4)` ile train 80.179, `repartition(8)` ile 80.211 satır çıktı. Kesin tekrar gerekiyorsa bölmeyi bir kez yapıp Parquet'e yaz ya da `siparis_id` hash'iyle böl.
4. **`features` çıktısı şaşırtır.** `(31,[4,20,...],[1.0,1.0,...])` = uzunluk, dolu konumlar, değerler. Sıfırların çoğu one-hot'tan gelir, saklanmaz. Bazı satırlar dense görünebilir; Spark hangisi az yer tutuyorsa onu seçer. Tek olasılığı almak için `probability[1]` çalışmaz, `vector_to_array("probability")[1]` gerekir.
5. **Küçük veride Spark yavaştır, bu hata değildir.** Aşağıdaki ölçüme bak. "Spark her zaman hızlıdır" beklentisini Bölüm 3'te bilerek kırıyoruz.

## Beklenen sonuçlar

Bu imajla, Apple Silicon Mac'te (ARM64, 10 çekirdek, OrbStack) container **içinde** ölçüldü: 2 GB driver belleği, 4 GB container sınırı. Spark `paralel görev sayısı: 10` yazar. Süreler bilgisayara göre değişir; 4 çekirdekli makinede yaklaşık iki katı sürer. AUC'ler ve satır sayıları aynı çıkmalı.

| Ölçüm | Değer |
|---|---|
| Geç teslim oranı | %23,7 |
| Null: `urun_agirlik_g` / `mesafe_km` | 1.523 / 972 |
| train / test | 80.211 / 19.789 |
| scikit-learn LR | AUC 0,821 · yaklaşık 0,2 sn |
| SparkML LR, ilk tur (eğitim + AUC ölçümü) | AUC 0,818 · yaklaşık 3 sn · 38 job = 34 eğitim + 4 değerlendirme |
| SparkML LR, ikinci tur (eğitim + AUC ölçümü) | AUC 0,818 · yaklaşık 1,4 sn · 38 job = 34 eğitim + 4 değerlendirme |
| CrossValidator (3 fold, 13 eğitim) | 10–15 sn · yaklaşık 316 job |
| CrossValidator (2 fold, 9 eğitim) | yaklaşık 8 sn · yaklaşık 217 job |
| En iyi RF (30 ağaç, derinlik 8) | AUC 0,816 |
| Zor sipariş (`drone`, ağırlık eksik) | olasılık 0,587 → tahmin 1 |
| Bütün notebook, baştan sona | 25–33 sn |

Job sayısı yaklaşıktır: Spark yalnız son job'ları hatırlar, tam liste Spark UI'dadır. Jobs sayfasında `CrossValidator egitimi` adını yalnız en sondaki eğitimin job'ları taşır; PySpark 3.5'te paralel fold eğitimleri job grubunu devralmaz.

`LR: ilk eğitim` / `LR: ikinci eğitim` açıklaması hem `fit()` hem `evaluator.evaluate()` boyunca etkindir: 38 job'ın 34'ü eğitim, 4'ü AUC ölçümüdür. LR'de job sayısı iterasyon sayısına birebir eşit değildir: bu veride 23 iterasyona karşılık 25 `RDDLossFunction` ve 1 `Summarizer` `treeAggregate` job'ı görülür. "Her iterasyon bir job" deme; "kayıp ve gradyan için veri üzerinden tekrar tekrar geçilir, bu birden fazla Spark işi açar" de.

RF, LR'yi geçmiyor. Bunu saklama; "karmaşık model her zaman kazanmaz" demek için iyi bir an.

## Dersten önce

- [ ] Bir gün önce `docker compose up --build` çalıştır; imaj inmiş olsun.
- [ ] Notebook'u baştan sona bir kez çalıştır, CV süresini not et. 40 saniyeyi geçiyorsa Bölüm 4'te `FOLD_SAYISI = 2` yap: 4 × 2 + 1 = 9 eğitim. Eğitim sayısı çıktısı ve tablo başlığı kendiliğinden değişir; hücrenin üstündeki metin 3 fold'u anlatır.
- [ ] Sonra **Kernel → Restart Kernel and Clear Outputs**. İki kernel açık kalırsa Spark UI 4041'e kayar.
- [ ] Bölüm 0'ı ders başlamadan çalıştır.
- [ ] Yan yana iki sekme: notebook ve `localhost:4040`.

## 35 dakikalık canlı akış

| Dakika | Bölüm | Ne yap, ne söyle |
|---|---|---|
| 00–05 | 1. scikit-learn | "Bunu biliyorsunuz." Hızlı geç. AUC ve süreyi tahtaya yaz. |
| 05–08 | 2.1–2.2 Session, okuma | Spark UI'ı aç. `X`/`y` ayırmadığımızı vurgula. Lazy okumayı hatırlat. |
| 08–12 | 2.3–2.4 Indexer, OHE | Estimator/Transformer ayrımını burada kur. `show()` ile yeni sütunları göster. |
| 12–16 | 2.5 VectorAssembler | **Dersin kalbi.** Önce hatayı yaşat, sonra `Imputer`. Bir `features` satırını elle oku. |
| 16–20 | 2.6–2.7 Pipeline | "Elle yaptığımız her şey tek nesne oldu." Süreyi tahtaya, scikit-learn'ün yanına yaz. |
| 20–25 | 3. Karşılaştırma, UI | Önce sor: "Neden yavaş?" Sonra Jobs → `LR: ilk eğitim` → Stages. Sor: "Eğitim ve AUC ölçümü birlikte kaç Spark işi açmış?" Cevap: 34 eğitim + 4 değerlendirme = 38. |
| 25–30 | 4. CrossValidator | Önce 13 eğitimi (2 fold'da 9) hesaplat, sonra hücreyi başlat: bu Mac'te yalnız 10–15 sn sürer. **Çalışırken** Jobs sayfasını yenile. |
| 30–35 | 5. Kaydet, skorla | `drone` siparişi. Şema elle yazılı: skorlama eğitim DataFrame'ine muhtaç değil. "Airflow'da gece çalışacak iş bu üç satır." |

Süre daralırsa: Bölüm 4'te sonuç tablosunu atla. 2.5 ve 5'i kısaltma.

## Gelebilecek 5 zor soru

**1. Yavaşsa neden SparkML kullanalım?**
Veri tek makineye sığıyorsa çoğu zaman kullanma. İki durumda değer: eğitim verisi belleğe sığmıyorsa ya da milyonlarca satırı zaten Spark'ta duran veriyle skorluyorsan. İkincisi veri mühendisinin daha sık gördüğü durumdur: veriyi dışarı taşımadan hattın içinde skorlarsın.

**2. scikit-learn modelimi Spark'ta skorlamada kullanabilir miyim?**
Evet. Modeli `pandas_udf` ya da `mapInPandas` içinde çağırırsın; her partition kendi parçasını skorlar. Eğitim verisi küçük, skorlanacak veri büyükse iyi bir yoldur. Bedeli: worker'larda aynı Python paketleri bulunmalı ve veri JVM ile Python arasında taşınır.

**3. Bu modeli bir API arkasında anlık tahmin için kullanabilir miyim?**
Doğrudan uygun değil. `PipelineModel` çalışmak için SparkSession ister ve tek satır için bile job planlanır. SparkML'in yeri batch ve streaming skorlamadır. Düşük gecikme gerekiyorsa modeli ONNX gibi bir biçime çevirmek ya da API modelini ayrı bir kütüphaneyle eğitmek gerekir.

**4. AUC'ler neden birebir aynı değil?**
Test satırları farklı: scikit-learn katmanlı bölmeyle 80.000/20.000, SparkML `randomSplit` ile 80.211/19.789 satır kullanır. Varsayılan ceza da farklı: `C=1.0` ve `regParam=0.0`. Ayrıca bizim SparkML hattı one-hot sütunlarını da ölçekliyor, scikit-learn hattı yalnız sayısalları. Fark 0,003 civarında ve model kalitesi hakkında bir şey söylemez.

**5. Cluster'a geçince kodda ne değişir?**
ML kodu değişmez. `master`, executor sayısı ve belleği, partition sayısı değişir. Yerel yollar (`data/`, `models/`) S3 ya da HDFS gibi bütün makinelerin gördüğü bir adrese taşınır. Model kaydederken yerel disk kullanmak cluster'da sık yapılan hatadır: parçalar farklı makinelerde kalır.
