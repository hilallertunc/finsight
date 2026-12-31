from datetime import timedelta

WINDOW = timedelta(minutes=5)
THRESHOLD = 4

# müşteri numarası -> son işlemlerinin saatleri
recent = {}


def check_velocity(customer_id, timestamp):
    times = recent.get(customer_id, [])

    # yalnızca son 5 dakikadakileri tut
    times = [t for t in times if timestamp - t < WINDOW]

    # şimdiki işlemi ekle ve sakla
    times.append(timestamp)
    recent[customer_id] = times

    return len(times) >= THRESHOLD