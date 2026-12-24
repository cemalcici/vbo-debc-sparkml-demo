"""Olist benzeri sentetik sipariş verisi üretir: data/siparisler.parquet

Hedef: gec_teslim (1 = sipariş söz verilen tarihten geç teslim edildi)
Kullanım: python veri_uret.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
SATIR_SAYISI = 100_000
CIKTI = Path(__file__).resolve().parent / "data" / "siparisler.parquet"

# eyalet: (sipariş payı, satıcıya tipik mesafe km, gecikme etkisi)
# Satıcıların çoğu São Paulo'da (SP) olduğu için uzak eyaletlerde mesafe büyür.
EYALETLER = {
    "SP": (0.42, 150, -0.5),
    "RJ": (0.13, 430, 0.5),
    "MG": (0.12, 550, -0.1),
    "RS": (0.06, 1100, 0.0),
    "PR": (0.05, 450, -0.3),
    "SC": (0.04, 650, 0.1),
    "BA": (0.04, 1700, 0.5),
    "DF": (0.03, 950, -0.1),
    "ES": (0.03, 850, 0.3),
    "GO": (0.03, 900, 0.0),
    "PE": (0.02, 2300, 0.2),
    "CE": (0.02, 2600, 0.5),
    "PA": (0.01, 2700, 0.5),
}

# kategori: (sipariş payı, tipik fiyat, tipik ağırlık g, gecikme etkisi)
KATEGORILER = {
    "ev_tekstili": (0.17, 90, 1500, 0.0),
    "saglik_guzellik": (0.16, 80, 500, -0.3),
    "spor": (0.14, 100, 1200, 0.0),
    "bilgisayar_aksesuar": (0.13, 110, 600, -0.1),
    "mobilya": (0.13, 150, 7000, 0.6),
    "oyuncak": (0.10, 95, 900, 0.1),
    "saat_hediyelik": (0.10, 170, 400, -0.2),
    "beyaz_esya": (0.07, 400, 12000, 0.7),
}

# odeme_tipi: (sipariş payı, gecikme etkisi) - boleto'nun onayı günler sürebilir
ODEME_TIPLERI = {
    "kredi_karti": (0.74, 0.0),
    "boleto": (0.19, 0.7),
    "kupon": (0.04, 0.1),
    "banka_karti": (0.03, -0.1),
}


def veri_uret() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    n = SATIR_SAYISI

    def sec(tablo):
        """Paylara göre kategori seçer; adları ve özellik sütunlarını döndürür."""
        paylar = np.array([v[0] for v in tablo.values()])
        idx = rng.choice(len(tablo), size=n, p=paylar / paylar.sum())
        ozellikler = np.array([v[1:] for v in tablo.values()], dtype=float)[idx]
        return np.array(list(tablo))[idx], ozellikler.T

    eyalet, (tipik_mesafe, eyalet_etki) = sec(EYALETLER)
    kategori, (tipik_fiyat, tipik_agirlik, kategori_etki) = sec(KATEGORILER)
    odeme_tipi, (odeme_etki,) = sec(ODEME_TIPLERI)

    mesafe_km = (tipik_mesafe * rng.lognormal(0, 0.45, n)).clip(5, 4000)
    fiyat = tipik_fiyat * rng.lognormal(0, 0.6, n)
    urun_agirlik_g = tipik_agirlik * rng.lognormal(0, 0.5, n)
    kargo_ucreti = (8 + 0.008 * mesafe_km + 0.0015 * urun_agirlik_g) * rng.lognormal(0, 0.2, n)
    # Taksit yalnız kredi kartında var
    taksit_sayisi = np.where(odeme_tipi == "kredi_karti", rng.geometric(0.35, n).clip(1, 12), 1)
    hafta_sonu = rng.binomial(1, 0.23, n)

    # Son terim bir etkileşim: ağır ürün uzağa gidiyorsa risk ayrıca artar.
    # Doğrusal model bunu doğrudan ifade edemez, ağaç tabanlı model edebilir.
    logit = (
        -2.6
        + 0.0009 * mesafe_km
        + 0.00006 * urun_agirlik_g
        + 0.6 * hafta_sonu
        + eyalet_etki
        + kategori_etki
        + odeme_etki
        + 2.6 * ((mesafe_km > 500) & (urun_agirlik_g > 3000))
    )
    gec_teslim = rng.binomial(1, 1 / (1 + np.exp(-logit)))

    df = pd.DataFrame(
        {
            "siparis_id": [f"S{i:06d}" for i in range(1, n + 1)],
            "eyalet": eyalet,
            "kategori": kategori,
            "odeme_tipi": odeme_tipi,
            "fiyat": fiyat.round(2),
            "kargo_ucreti": kargo_ucreti.round(2),
            "mesafe_km": mesafe_km.round(1),
            "urun_agirlik_g": urun_agirlik_g.round(0),
            "taksit_sayisi": taksit_sayisi,
            "hafta_sonu": hafta_sonu,
            "gec_teslim": gec_teslim,
        }
    )

    # Gerçek hayattaki gibi eksik ölçümler (Parquet'te null olur)
    df.loc[rng.random(n) < 0.015, "urun_agirlik_g"] = np.nan
    df.loc[rng.random(n) < 0.010, "mesafe_km"] = np.nan
    return df


def main():
    df = veri_uret()
    oran = df["gec_teslim"].mean()
    assert len(df) == SATIR_SAYISI and df["siparis_id"].is_unique
    assert 0.22 <= oran <= 0.28, f"pozitif oranı beklenen aralıkta değil: {oran:.3f}"

    CIKTI.parent.mkdir(exist_ok=True)
    df.to_parquet(CIKTI, index=False)
    print(f"{CIKTI} yazıldı: {len(df):,} satır, geç teslim oranı %{oran * 100:.1f}")
    print("Null sayıları:", df.isna().sum().loc[lambda s: s > 0].to_dict())


if __name__ == "__main__":
    main()
