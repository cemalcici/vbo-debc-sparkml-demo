# SparkML 101 — VBO Data Engineering Bootcamp bonus dersi

Sipariş geç teslim tahminini önce scikit-learn, sonra SparkML ile çözen uygulamalı demo. Her şey kendi bilgisayarında, tek container içinde çalışır.

## Gerekenler

- Docker ve Docker Compose v2 (Docker Desktop ya da OrbStack yeterli; Apple Silicon/ARM64 Mac'te denendi)
- Docker'a ayrılmış en az 4 GB bellek
- Boş `8888` ve `4040` portları

## Çalıştır

```bash
docker compose up --build
```

İlk build paketleri indirir; süresi internet hızına bağlıdır. **Dersten önce bir kez çalıştır.** Sonraki açılışlar birkaç saniye sürer.

1. JupyterLab'i aç: <http://localhost:8888> (şifre ve token yok)
2. `01_sparkml_101.ipynb` dosyasını aç, hücreleri sırayla çalıştır (`Shift + Enter`). Veri ilk hücrede kendiliğinden üretilir.
3. `SparkSession` hücresinden sonra Spark UI'ı aç: <http://localhost:4040>

Kapatmak için `Ctrl + C`, ardından `docker compose down`. Notebook, veri ve model bu klasörde kalır.

Terminali boş tutmak istersen arka planda başlat: `docker compose up -d --build`. `docker compose ps` çıktısında `healthy` görünce JupyterLab hazırdır; `docker compose down` ile kapanır.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `01_sparkml_101.ipynb` | Ders notebook'u |
| `veri_uret.py` | 100.000 satırlık sentetik sipariş verisi üretir |
| `Dockerfile`, `docker-compose.yml` | Python 3.11, Java 17, PySpark 3.5, JupyterLab |
| `EGITMEN_NOTU.md` | Eğitmen için anlatım rehberi |
| `data/`, `models/` | Notebook çalışınca oluşur, git'e girmez |

## Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| `SparkSession` hücresinde kırmızı `WARN NativeCodeLoader` satırı | Hata değil. Hadoop'un yerel kütüphanesi yok, Spark Java sürümünü kullanır. |
| `localhost:4040` açılmıyor | Spark UI yalnız `SparkSession` açıkken vardır. Önce o hücreyi çalıştır. |
| Spark "4041" portundan söz ediyor | Başka bir notebook da Spark açmış. Diğer kernel'ı kapat, bu notebook'un kernel'ını yeniden başlat. |
| `port is already allocated` | 8888 ya da 4040'ı kullanan programı kapat. |
| Kernel aniden ölüyor | Docker'ın bellek sınırını en az 4 GB yap. |
| Linux'ta `Permission denied` | `id -u` çıktın 1000 değildir. `KULLANICI_UID=$(id -u) docker compose up --build` ile başlat. |

## Güvenlik notu

JupyterLab yerel derste kolaylık olsun diye bilerek şifresiz ve tokensızdır. Portlar yalnız `127.0.0.1`'e bağlıdır; `docker-compose.yml` içindeki bu adresi kaldırma.

Bu kurulum **güvenilir, kişisel bir bilgisayar** ve **Docker Engine 28 veya üstünü** varsayar (`docker version` ile bak). Daha eski Engine sürümlerinde aynı yerel ağdaki cihazlar `127.0.0.1`'e bağlı portlara da ulaşabilir. Bilgisayarı paylaşıyorsan diğer kullanıcılar da JupyterLab'i açabilir.

Bu varsayımlar sana uymuyorsa token aç: `Dockerfile` içindeki `--IdentityProvider.token=` değerini `--IdentityProvider.token=uzun-rastgele-bir-deger` yap, `docker compose up --build` ile yeniden başlat ve girişte bu değeri yaz. Token yalnız JupyterLab'i korur, Spark UI'ı (4040) korumaz.
