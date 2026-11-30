
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ---------------------------------
# 1. 기본 설정
# ---------------------------------
st.set_page_config(
    page_title="오늘의 날씨 ☁️",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")
API_URL = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0"

# 전국 17개 시·도 대표 지점의 기상청 격자 좌표
# 각 지역의 대표 도시를 기준으로 한 좌표
REGIONS = {
    "서울특별시": {"nx": 60, "ny": 127, "city": "서울"},
    "부산광역시": {"nx": 98, "ny": 76, "city": "부산"},
    "대구광역시": {"nx": 89, "ny": 90, "city": "대구"},
    "인천광역시": {"nx": 55, "ny": 124, "city": "인천"},
    "광주광역시": {"nx": 58, "ny": 74, "city": "광주"},
    "대전광역시": {"nx": 67, "ny": 100, "city": "대전"},
    "울산광역시": {"nx": 102, "ny": 84, "city": "울산"},
    "세종특별자치시": {"nx": 66, "ny": 103, "city": "세종"},
    "경기도": {"nx": 60, "ny": 121, "city": "수원"},
    "강원특별자치도": {"nx": 73, "ny": 134, "city": "춘천"},
    "충청북도": {"nx": 69, "ny": 106, "city": "청주"},
    "충청남도": {"nx": 55, "ny": 100, "city": "홍성"},
    "전북특별자치도": {"nx": 63, "ny": 89, "city": "전주"},
    "전라남도": {"nx": 51, "ny": 67, "city": "무안"},
    "경상북도": {"nx": 91, "ny": 106, "city": "안동"},
    "경상남도": {"nx": 90, "ny": 77, "city": "창원"},
    "제주특별자치도": {"nx": 53, "ny": 38, "city": "제주"},
}

# ---------------------------------
# 2. 화면 디자인
# ---------------------------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #EFF5FF 0%, #FDFBFF 55%, #FFF8F2 100%);
}

.main .block-container {
    max-width: 1150px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #425C85;
}

.weather-card {
    background: rgba(255,255,255,0.85);
    border: 1px solid #E3EAF7;
    border-radius: 22px;
    padding: 22px;
    margin-bottom: 12px;
    box-shadow: 0 5px 18px rgba(105,130,170,0.08);
}

.weather-time {
    background: #F2F6FF;
    border-radius: 15px;
    padding: 14px 10px;
    margin-top: 10px;
    text-align: center;
}

.weather-temp {
    font-size: 35px;
    font-weight: 800;
    color: #456C9E;
}

.weather-small {
    color: #8193AC;
    font-size: 13px;
}

.weather-icon {
    font-size: 34px;
}

.weather-label {
    color: #526C91;
    font-weight: 700;
    font-size: 16px;
}

.footer {
    color: #93A2B8;
    text-align: center;
    font-size: 12px;
    padding: 25px 0;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------
# 3. API 키 불러오기
# ---------------------------------
try:
    API_KEY = unquote(str(st.secrets["kma_api"]).strip())
except Exception:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Settings → Secrets에서 "
        "kma_api 설정을 확인해 주세요."
    )
    st.stop()

# ---------------------------------
# 4. 공통 API 요청 함수
# ---------------------------------
def request_weather(endpoint, params):

    url = f"{API_URL}/{endpoint}"

    params.update({
        "serviceKey": API_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON"
    })

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    header = data.get("response", {}).get("header", {})

    if header.get("resultCode") != "00":
        raise Exception(
            header.get("resultMsg", "기상청 API 오류")
        )

    body = data.get("response", {}).get("body", {})
    items = body.get("items", {}).get("item", [])

    if isinstance(items, dict):
        items = [items]

    return items


# ---------------------------------
# 5. 발표 시각 계산
# ---------------------------------
def get_forecast_base_time():

    now = datetime.now(KST) - timedelta(minutes=10)

    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]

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


def get_current_base_time():

    now = datetime.now(KST)

    if now.minute < 10:
        now -= timedelta(hours=1)

    return now.replace(
        minute=0,
        second=0,
        microsecond=0
    )


# ---------------------------------
# 6. 현재 기온 조회
# ---------------------------------
@st.cache_data(ttl=600)
def get_current_weather(nx, ny):

    base = get_current_base_time()

    items = request_weather(
        "getUltraSrtNcst",
        {
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H00"),
            "nx": nx,
            "ny": ny
        }
    )

    result = {}

    for item in items:
        result[item["category"]] = item["obsrValue"]

    return result


# ---------------------------------
# 7. 3일 예보 조회
# ---------------------------------
@st.cache_data(ttl=1800)
def get_forecast(nx, ny):

    base = get_forecast_base_time()

    items = request_weather(
        "getVilageFcst",
        {
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H00"),
            "nx": nx,
            "ny": ny
        }
    )

    return items


# ---------------------------------
# 8. 날씨 상태 및 이모지
# ---------------------------------
def get_weather_info(sky, pty):

    pty = str(pty)
    sky = str(sky)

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
        return "빗방울/눈날림", "🌨️"

    elif pty == "7":
        return "눈날림", "❄️"

    if sky == "1":
        return "맑음", "☀️"

    elif sky == "3":
        return "구름 많음", "⛅"

    elif sky == "4":
        return "흐림", "☁️"

    return "정보 없음", "🌤️"


# ---------------------------------
# 9. 예보 데이터 정리
# ---------------------------------
def organize_forecast(items):

    forecast = {}
    daily_temp = {}

    for item in items:

        date = item["fcstDate"]
        time = item["fcstTime"]
        category = item["category"]
        value = item["fcstValue"]

        if date not in forecast:
            forecast[date] = {}

        if time not in forecast[date]:
            forecast[date][time] = {}

        forecast[date][time][category] = value

        if date not in daily_temp:
            daily_temp[date] = {}

        if category in ["TMN", "TMX"]:
            daily_temp[date][category] = value

    return forecast, daily_temp


# ---------------------------------
# 10. 시간대별 예보 선택
# ---------------------------------
def get_time_forecast(day_data, slot):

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

    # 오늘 이미 지난 시간대는 표시하지 않음
    if date.today() == now.date():
        if target < now.hour - 1:
            return None

    selected = min(
        available,
        key=lambda x: abs(x[2] - target)
    )

    return selected[1]


# ---------------------------------
# 11. 화면 상단
# ---------------------------------
st.title("☁️ 오늘의 날씨")
st.caption("오늘 하루도 날씨와 함께 기분 좋게 시작해요!")

col1, col2 = st.columns([3, 1])

with col1:
    region = st.selectbox(
        "📍 날씨를 확인할 지역을 선택하세요",
        list(REGIONS.keys())
    )

with col2:
    st.write("")
    st.write("")
    if st.button("🔄 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

location = REGIONS[region]

nx = location["nx"]
ny = location["ny"]

st.markdown(
    f"### 📍 {region} · {location['city']} 대표 지점"
)

# ---------------------------------
# 12. 날씨 데이터 가져오기
# ---------------------------------
current = None
forecast = None
daily_temp = {}

try:
    current = get_current_weather(nx, ny)

except Exception as e:
    st.warning(f"현재 기온을 불러오지 못했습니다: {e}")

try:
    items = get_forecast(nx, ny)
    forecast, daily_temp = organize_forecast(items)

except Exception as e:
    st.error(f"예보 정보를 불러오지 못했습니다: {e}")


# ---------------------------------
# 13. 현재 날씨 표시
# ---------------------------------
st.markdown("## 🌈 지금 이 순간")

if current:

    temp = current.get("T1H", "--")
    humidity = current.get("REH", "--")
    rain = current.get("RN1", "강수 정보 없음")

    st.markdown(f"""
    <div class="weather-card">
        <div style="color:#8298B7; font-size:16px;">
            현재 기온
        </div>
        <div style="font-size:76px; font-weight:850; color:#456C9E;">
            {temp}°
        </div>
        <div style="color:#8193AC; font-size:15px;">
            {region}의 현재 관측 기온
        </div>
        <hr style="border:0; border-top:1px solid #E8EDF5;">
        <div style="display:flex; justify-content:space-around; flex-wrap:wrap;">
            <div>💧 습도<br><b>{humidity}%</b></div>
            <div>🌧️ 1시간 강수량<br><b>{rain}</b></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.info("현재 기온 정보가 없습니다.")

# ---------------------------------
# 14. 오늘 최저·최고 기온
# ---------------------------------
st.markdown("## 🌡️ 오늘의 기온")

today_key = datetime.now(KST).strftime("%Y%m%d")
today_temp = daily_temp.get(today_key, {})

min_temp = today_temp.get("TMN", "--")
max_temp = today_temp.get("TMX", "--")

c1, c2 = st.columns(2)

with c1:
    st.markdown(f"""
    <div class="weather-card" style="text-align:center;">
        <div style="font-size:30px;">🌙</div>
        <div class="weather-small">오늘의 최저 기온</div>
        <div class="weather-temp">{min_temp}°</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="weather-card" style="text-align:center;">
        <div style="font-size:30px;">☀️</div>
        <div class="weather-small">오늘의 최고 기온</div>
        <div class="weather-temp">{max_temp}°</div>
    </div>
    """, unsafe_allow_html=True)


# ---------------------------------
# 15. 3일간의 날씨 예보
# ---------------------------------
st.markdown("## 🗓️ 앞으로 3일간의 날씨")
st.caption("아침 · 정오 · 저녁 시간대별 예보")

if forecast:

    now = datetime.now(KST)

    for day_offset in range(3):

        target_date = now.date() + timedelta(days=day_offset)
        date_key = target_date.strftime("%Y%m%d")

        day_data = forecast.get(date_key, {})

        day_names = ["오늘", "내일", "모레"]
        day_name = day_names[day_offset]

        st.markdown(
            f"### 📅 {day_name} ({target_date.strftime('%m월 %d일')})"
        )

        day_min = daily_temp.get(date_key, {}).get("TMN", "--")
        day_max = daily_temp.get(date_key, {}).get("TMX", "--")

        st.markdown(
            f"최저 **{day_min}°**  ·  최고 **{day_max}°**"
        )

        columns = st.columns(3)

        for i, slot in enumerate(["아침", "정오", "저녁"]):

            values = get_time_forecast(day_data, slot)

            with columns[i]:

                if values:

                    temp = values.get("TMP", "--")
                    sky = values.get("SKY", "1")
                    pty = values.get("PTY", "0")
                    pop = values.get("POP", "--")
                    reh = values.get("REH", "--")

                    weather, emoji = get_weather_info(
                        sky, pty
                    )

                    st.markdown(f"""
                    <div class="weather-card" style="text-align:center;">
                        <div class="weather-label">{slot}</div>
                        <div class="weather-icon">{emoji}</div>
                        <div class="weather-temp">{temp}°</div>
                        <div style="color:#647D9F; font-size:14px;">
                            {weather}
                        </div>
                        <hr style="border:0; border-top:1px solid #E8EDF5;">
                        <div class="weather-small">
                            ☔ 강수확률 {pop}%
                        </div>
                        <div class="weather-small">
                            💧 습도 {reh}%
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                else:

                    st.markdown("""
                    <div class="weather-card" style="text-align:center;">
                        <div class="weather-label">
                            예보 없음
                        </div>
                        <div class="weather-icon">🌥️</div>
                        <div class="weather-small">
                            해당 시간대의<br>자료가 없습니다.
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

        st.divider()

else:
    st.info("예보 데이터가 준비되지 않았습니다.")

# ---------------------------------
# 16. 하단 안내
# ---------------------------------
st.markdown("""
<div class="footer">
    ☁️ 기상청 단기예보 조회서비스 활용<br>
    데이터 제공: 기상청 · 공공데이터포털<br>
    본 서비스의 날씨 정보는 기상청 API 응답을 기준으로 합니다.
</div>
""", unsafe_allow_html=True)

