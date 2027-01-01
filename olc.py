from mock_boa.core_banking import generate_batch, generate_rapid_burst
from stream_processing.rule_engine import apply_rules

#  10.000 sahte islem 
islemler = generate_batch(size=10000)

# 20 tane art arda islem 
for _ in range(20):
    islemler.extend(generate_rapid_burst())

# islemleri zamana gore sırala
islemler.sort(key=lambda islem: islem.timestamp)

toplam = {}
yakalanan = {}

for islem in islemler:
   
    veri = islem.model_dump()
    veri["transaction_hour"] = islem.timestamp.hour
    sonuc = apply_rules(veri)

  
    tur = islem.anomaly_reason or "Normal işlem"
    toplam[tur] = toplam.get(tur, 0) + 1
    if sonuc["rule_triggered"]:
        yakalanan[tur] = yakalanan.get(tur, 0) + 1


for tur in toplam:
    print(tur, "| toplam:", toplam[tur], "| şüpheli denen:", yakalanan.get(tur, 0))