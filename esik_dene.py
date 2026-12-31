from mock_boa.core_banking import generate_batch, generate_rapid_burst
from stream_processing import velocity

# 1) veriyi bir kez üret: bütün eşikler aynı veriyle denenecek
islemler = generate_batch(size=10000, anomaly_rate=0)
for _ in range(20):
    islemler.extend(generate_rapid_burst())
islemler.sort(key=lambda islem: islem.timestamp)

# 2) her eşiği sırayla dene
for esik in [2, 3, 4, 5, 6, 8]:
    velocity.THRESHOLD = esik
    velocity.recent.clear()

    dogru_alarm = 0
    yanlis_alarm = 0
    kacan = 0

    for islem in islemler:
        hizli = velocity.check_velocity(islem.customer_id, islem.timestamp)
        if hizli and islem.is_anomaly:
            dogru_alarm += 1
        elif hizli:
            yanlis_alarm += 1
        elif islem.is_anomaly:
            kacan += 1

    recall = 100 * dogru_alarm / (dogru_alarm + kacan)
    print("Eşik:", esik, "| yakalanan:", dogru_alarm, "| kaçan:", kacan,
          "| yanlış alarm:", yanlis_alarm, "| recall: %", round(recall, 1))