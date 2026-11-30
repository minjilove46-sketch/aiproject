
def get_time_forecast(day_data, slot, target_date):

    now = datetime.now(KST)

    slots = {
        "아침": (6, 10, 9),
        "정오": (11, 14, 12),
        "저녁": (17, 20, 18)
    }

    start, end, target = slots[slot]

    available = []

    for time, values in day_data.items():

        hour = int(time[:2])

        if start <= hour <= end:

            if not values.get("TMP"):
                continue

            available.append((time, values, hour))

    if not available:
        return None

    # 오늘 날짜라면 이미 지난 시간대 제외
    if target_date == now.date():
        if target < now.hour - 1:
            return None

    selected = min(
        available,
        key=lambda x: abs(x[2] - target)
    )

    return selected[1]
