from mock_boa.core_banking import generate_batch, generate_rapid_burst
from stream_processing.rule_engine import apply_rules
from stream_processing.velocity import check_velocity

# 1) 10.000 sahte işlem üret
islemler = generate_batch(size=10000)

# 2) 20 tane art arda işlem grubu ekle
for _ in range(20):
    islemler.extend(generate_rapid_burst())

# 3) işlemleri zamana göre sırala
islemler.sort(key=lambda islem: islem.timestamp)

toplam = {}
yakalanan = {}

for islem in islemler:
    # 4) işlemi eski kurallara sor
    veri = islem.model_dump()
    veri["transaction_hour"] = islem.timestamp.hour
    sonuc = apply_rules(veri)

    # 5) işlemi hız kuralına sor
    hizli = check_velocity(islem.customer_id, islem.timestamp)

    # 6) türüne göre say
    tur = islem.anomaly_reason or "Normal işlem"
    toplam[tur] = toplam.get(tur, 0) + 1
    if sonuc["rule_triggered"] or hizli:
        yakalanan[tur] = yakalanan.get(tur, 0) + 1

# 7) sonucu yazdır
for tur in toplam:
    print(tur, "| toplam:", toplam[tur], "| şüpheli denen:", yakalanan.get(tur, 0))