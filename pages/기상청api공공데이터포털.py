
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="오늘의 날씨",
    page_icon="☁️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

# 전국 17개 시·도 대표 좌표
REGIONS = {
    "서울특별시": (60, 127, "서울"),
    "부산광역시": (98, 76, "부산"),
    "대구광역시": (89, 90, "대구"),
    "인천광역시": (55, 124, "인천"),
    "광주광역시": (58, 74, "광주"),
    "대전광역시": (67, 100, "대전"),
    "울산광역시": (102, 84, "울산"),
    "세종특별자치시": (66, 103, "세종"),
    "경기도": (60, 121, "수원"),
    "강원특별자치도": (73, 134, "춘천"),
    "충청북도": (69, 106, "청주"),
    "충청남도": (55, 100, "홍성"),
    "전북특별자치도": (63, 89, "전주"),
    "전라남도": (51, 67, "무안"),
    "경상북도": (91, 106, "안동"),
    "경상남도": (90, 77, "창원"),
    "제주특별자치도": (53, 38, "제주")
}


# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        180deg,
        #EDF5FF 0%,
        #F8F7FF 55%,
        #FFF8F3 100%
    );
}

.main .block-container {
    max-width: 1150px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #48658C;
}

.weather-card {
    background: rgba(255,255,255,0.90);
    border: 1px solid #E4EAF5;
    border-radius: 20px;
    padding: 18px;
    margin-bottom: 12px;
    box-shadow: 0 4px 15px rgba(90,120,160,0.06);
}

.stMetric {
    background: white;
    padding: 14px;
    border-radius: 16px;
    border: 1px solid #E5ECF7;
}

.footer {
    text-align: center;
    color: #93A4BA;
    font-size: 12px;
    padding: 25px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. API 인증키
# ==========================================

try:
    API_KEY = unquote(
        str(st.secrets["kma_api"]).strip()
    )

except Exception:
    st.error(
        "API 인증키를 찾을 수 없습니다.\n\n"
        "Streamlit Cloud → Settings → Secrets에서 "
        "kma_api 설정을 확인해 주세요."
    )
    st.stop()


# ==========================================
# 4. 현재 시간
# ==========================================

def get_now():
    return datetime.now(KST)


# ==========================================
# 5. 기상청 발표 시간 계산
# ==========================================

def get_current_base_time():

    now = get_now()

    if now.minute < 10:
        now -= timedelta(hours=1)

    return now.replace(
        minute=0,
        second=0,
        microsecond=0
    )


def get_forecast_base_time():

    now = get_now() - timedelta(minutes=10)

    base_hours = [
        2, 5, 8, 11, 14, 17, 20, 23
    ]

    for hour in reversed(base_hours):

        candidate = now.replace(
            hour=hour,
            minute=0,
            second=0,
            microsecond=0
        )

        if candidate <= now:
            return candidate

    yesterday = now - timedelta(days=1)

    return yesterday.replace(
        hour=23,
        minute=0,
        second=0,
        microsecond=0
    )


# ==========================================
# 6. API 요청 함수
# ==========================================

def request_api(endpoint, params):

    url = f"{API_URL}/{endpoint}"

    request_params = {
        **params,
        "serviceKey": API_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON"
    }

    response = requests.get(
        url,
        params=request_params,
        timeout=20
    )

    response.raise_for_status()

    try:
        data = response.json()

    except ValueError:
        raise Exception(
            "API 응답을 JSON으로 읽을 수 없습니다. "
            "인증키와 서비스 승인을 확인해 주세요."
        )

    header = (
        data.get("response", {})
        .get("header", {})
    )

    if header.get("resultCode") != "00":
        raise Exception(
            header.get("resultMsg", "기상청 API 오류")
        )

    body = (
        data.get("response", {})
        .get("body", {})
    )

    items = body.get(
        "items", {}
    ).get("item", [])

    if isinstance(items, dict):
        items = [items]

    return items


# ==========================================
# 7. 현재 날씨 조회
# ==========================================

@st.cache_data(ttl=600)
def get_current_weather(nx, ny):

    base = get_current_base_time()

    items = request_api(
        "getUltraSrtNcst",
        {
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H%M"),
            "nx": nx,
            "ny": ny
        }
    )

    result = {}

    for item in items:
        result[item["category"]] = item["obsrValue"]

    return result


# ==========================================
# 8. 3일 예보 조회
# ==========================================

@st.cache_data(ttl=1800)
def get_forecast(nx, ny):

    base = get_forecast_base_time()

    items = request_api(
        "getVilageFcst",
        {
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H%M"),
            "nx": nx,
            "ny": ny
        }
    )

    return items


# ==========================================
# 9. 날씨 상태와 이모지
# ==========================================

def get_weather_info(sky, pty):

    sky = str(sky)
    pty = str(pty)

    if pty == "1":
        return "비", "🌧️"

    elif pty == "2":
        return "비/눈", "🌨️"

    elif pty == "3":
        return "눈", "❄️"

    elif pty == "4":
        return "소나기", "🌦️"

    elif pty == "5":
        return "빗방울", "🌦️"

    elif pty == "6":
        return "빗방울과 눈날림", "🌨️"

    elif pty == "7":
        return "눈날림", "❄️"

    if sky == "1":
        return "맑음", "☀️"

    elif sky == "3":
        return "구름 많음", "⛅"

    elif sky == "4":
        return "흐림", "☁️"

    return "정보 없음", "🌤️"


# ==========================================
# 10. 예보 데이터 정리
# ==========================================

def organize_forecast(items):

    forecast = {}
    daily_temp = {}

    for item in items:

        date_key = item["fcstDate"]
        time_key = item["fcstTime"]
        category = item["category"]
        value = item["fcstValue"]

        forecast.setdefault(date_key, {})
        forecast[date_key].setdefault(time_key, {})

        forecast[date_key][time_key][category] = value

        daily_temp.setdefault(date_key, {})

        if category in ["TMN", "TMX"]:
            daily_temp[date_key][category] = value

    return forecast, daily_temp


# ==========================================
# 11. 시간대별 예보 선택
# ==========================================

def get_time_forecast(day_data, slot, target_date):

    slots = {
        "아침": (6, 10, 8),
        "정오": (11, 14, 12),
        "저녁": (17, 20, 18)
    }

    start, end, target = slots[slot]

    available = []

    for time_key, values in day_data.items():

        # 기온 자료가 있는 시간만 사용
        if "TMP" not in values:
            continue

        hour = int(time_key[:2])
        minute = int(time_key[2:])

        # 실제 예보 시간 저장
        forecast_time = datetime(
            target_date.year,
            target_date.month,
            target_date.day,
            hour,
            minute,
            tzinfo=KST
        )

        available.append({
            "values": values,
            "hour": hour,
            "minute": minute,
            "datetime": forecast_time
        })

    if not available:
        return None

    # 해당 시간대의 예보가 있다면 우선 사용
    matched = [
        item for item in available
        if start <= item["hour"] <= end
    ]

    if matched:

        selected = min(
            matched,
            key=lambda x: (
                abs(x["hour"] - target),
                x["minute"]
            )
        )

    else:

        # 시간대 예보가 없다면
        # 해당 날짜에서 목표 시간과 가장 가까운 자료 선택
        selected = min(
            available,
            key=lambda x: abs(
                x["hour"] * 60 + x["minute"]
                - target * 60
            )
        )

    return selected


# ==========================================
# 12. 날씨 카드 출력
# ==========================================

def show_weather_card(slot, result):

    if result is None:

        st.markdown(f"""
        <div class="weather-card" style="text-align:center;">
            <div style="font-size:18px;color:#647B9B;">
                {slot}
            </div>
            <div style="font-size:38px;">☁️</div>
            <div style="color:#8290A5;">
                기상청 예보 자료가 아직 없습니다.
            </div>
        </div>
        """, unsafe_allow_html=True)

        return

    values = result["values"]

    temp = values.get("TMP", "--")
    sky = values.get("SKY", "1")
    pty = values.get("PTY", "0")
    pop = values.get("POP", "--")
    reh = values.get("REH", "--")

    weather, emoji = get_weather_info(sky, pty)

    actual_time = (
        f'{result["hour"]:02d}:'
        f'{result["minute"]:02d}'
    )

    st.markdown(f"""
    <div class="weather-card" style="text-align:center;">

        <div style="
            font-size:18px;
            font-weight:700;
            color:#647B9B;
        ">
            {slot}
        </div>

        <div style="font-size:38px;margin-top:8px;">
            {emoji}
        </div>

        <div style="
            font-size:36px;
            font-weight:850;
            color:#456C9E;
        ">
            {temp}°
        </div>

        <div style="color:#647B9B;font-size:14px;">
            {weather}
        </div>

        <div style="
            font-size:11px;
            color:#9AA9BD;
            margin-top:6px;
        ">
            예보 기준 시간 {actual_time}
        </div>

        <hr style="
            border:0;
            border-top:1px solid #E5ECF7;
            margin:12px 0;
        ">

        <div style="font-size:13px;color:#8295B0;">
            ☔ 강수확률 {pop}%
        </div>

        <div style="font-size:13px;color:#8295B0;">
            💧 습도 {reh}%
        </div>

    </div>
    """, unsafe_allow_html=True)


# ==========================================
# 13. 화면 제목
# ==========================================

st.title("☁️ 오늘의 날씨")

st.markdown(
    "### 날씨를 확인하고 오늘 하루를 준비해 보세요! 🌷"
)

st.write("")


# ==========================================
# 14. 지역 선택
# ==========================================

col1, col2 = st.columns([3, 1])

with col1:

    region = st.selectbox(
        "📍 날씨를 확인할 지역",
        list(REGIONS.keys())
    )

with col2:

    st.write("")

    if st.button("🔄 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

nx, ny, city = REGIONS[region]

st.caption(
    f"📍 {region} · {city} 대표 지점 기준"
)


# ==========================================
# 15. API 데이터 불러오기
# ==========================================

current = None
forecast = {}
daily_temp = {}

current_error = None
forecast_error = None

try:

    current = get_current_weather(nx, ny)

except Exception as e:

    current_error = str(e)

try:

    items = get_forecast(nx, ny)

    forecast, daily_temp = organize_forecast(items)

except Exception as e:

    forecast_error = str(e)


# ==========================================
# 16. 현재 날씨
# ==========================================

st.write("")

st.header("🌈 지금 이 순간")

if current:

    temp = current.get("T1H", "--")
    humidity = current.get("REH", "--")
    rain = current.get("RN1", "--")

    st.markdown(f"""
    <div style="
        background:linear-gradient(135deg,#DCEBFF,#F1E9FF);
        padding:30px;
        border-radius:25px;
        text-align:center;
        margin-bottom:15px;
    ">

        <div style="font-size:18px;color:#6682A8;">
            {city} 현재 기온
        </div>

        <div style="
            font-size:85px;
            font-weight:850;
            color:#426B9F;
            line-height:1.3;
        ">
            {temp}°
        </div>

        <div style="font-size:15px;color:#7189A9;">
            현재 관측 기온
        </div>

    </div>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns(2)

    with c1:
        st.metric("💧 현재 습도", f"{humidity}%")

    with c2:
        st.metric("🌧️ 1시간 강수량", f"{rain}")

else:

    st.warning("현재 기온 정보를 불러오지 못했습니다.")

    if current_error:
        st.caption(current_error)


# ==========================================
# 17. 오늘 최저·최고 기온
# ==========================================

st.write("")

st.header("🌡️ 오늘의 기온")

today = get_now().date()
today_key = today.strftime("%Y%m%d")

today_data = daily_temp.get(today_key, {})

min_temp = today_data.get("TMN", "--")
max_temp = today_data.get("TMX", "--")

c1, c2 = st.columns(2)

with c1:

    st.metric(
        "🌙 오늘의 최저 기온",
        f"{min_temp}°"
    )

with c2:

    st.metric(
        "☀️ 오늘의 최고 기온",
        f"{max_temp}°"
    )


# ==========================================
# 18. 3일간의 예보
# ==========================================

st.write("")

st.header("🗓️ 앞으로 3일간의 날씨")

st.caption(
    "아침 · 정오 · 저녁 시간대별 날씨 예보"
)

if forecast:

    day_names = ["오늘", "내일", "모레"]

    for day_offset in range(3):

        target_date = today + timedelta(days=day_offset)

        date_key = target_date.strftime("%Y%m%d")

        day_data = forecast.get(date_key, {})

        day_min = daily_temp.get(
            date_key, {}
        ).get("TMN", "--")

        day_max = daily_temp.get(
            date_key, {}
        ).get("TMX", "--")

        st.write("")

        with st.container(border=True):

            st.subheader(
                f"📅 {day_names[day_offset]} "
                f"({target_date.strftime('%m월 %d일')})"
            )

            st.markdown(
                f"**최저 {day_min}°  |  최고 {day_max}°**"
            )

            columns = st.columns(3)

            for index, slot in enumerate(
                ["아침", "정오", "저녁"]
            ):

                result = get_time_forecast(
                    day_data,
                    slot,
                    target_date
                )

                with columns[index]:

                    show_weather_card(
                        slot,
                        result
                    )

else:

    st.warning(
        "기상청 예보 정보를 가져오지 못했습니다."
    )

    if forecast_error:
        st.caption(f"오류 내용: {forecast_error}")


# ==========================================
# 19. 하단 안내
# ==========================================

st.write("")

st.markdown("""
<div class="footer">
    ☁️ 오늘의 날씨 웹앱<br>
    기상청 단기예보 조회서비스 활용<br>
    자료 제공: 기상청 · 공공데이터포털
</div>
""", unsafe_allow_html=True)
