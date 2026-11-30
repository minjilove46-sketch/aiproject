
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

p {
    color: #647B9B;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 17px;
    border-radius: 18px;
    border: 1px solid #E5ECF7;
    box-shadow: 0 3px 12px rgba(90,120,160,0.06);
}

div[data-testid="stMetricValue"] {
    color: #456C9E;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255,255,255,0.82);
    border-radius: 20px;
    border-color: #E4EAF5;
}

.stButton button {
    border-radius: 12px;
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
    API_KEY = unquote(str(st.secrets["kma_api"]).strip())

except Exception:
    st.error(
        "API 인증키를 찾을 수 없습니다.\n\n"
        "Streamlit Cloud → Settings → Secrets에서 "
        "kma_api 설정을 확인해 주세요."
    )
    st.stop()


# ==========================================
# 4. 시간 설정
# ==========================================

def get_now():
    return datetime.now(KST)


def get_current_base_time():

    now = get_now()

    if now.minute < 10:
        now = now - timedelta(hours=1)

    return now.replace(
        minute=0,
        second=0,
        microsecond=0
    )


def get_forecast_base_time():

    now = get_now() - timedelta(minutes=10)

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


# ==========================================
# 5. 기상청 API 요청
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
            "API 응답을 읽을 수 없습니다. "
            "인증키와 API 활용 승인을 확인해 주세요."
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

    items = body.get("items", {}).get("item", [])

    if isinstance(items, dict):
        items = [items]

    return items


# ==========================================
# 6. 현재 날씨 조회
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
# 7. 3일 예보 조회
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
# 8. 날씨 상태와 이모지
# ==========================================

def get_weather_info(sky, pty):

    sky = str(sky)
    pty = str(pty)

    if pty == "1":
        return "비", "🌧️"

    if pty == "2":
        return "비/눈", "🌨️"

    if pty == "3":
        return "눈", "❄️"

    if pty == "4":
        return "소나기", "🌦️"

    if pty == "5":
        return "빗방울", "🌦️"

    if pty == "6":
        return "빗방울과 눈날림", "🌨️"

    if pty == "7":
        return "눈날림", "❄️"

    if sky == "1":
        return "맑음", "☀️"

    if sky == "3":
        return "구름 많음", "⛅"

    if sky == "4":
        return "흐림", "☁️"

    return "정보 없음", "🌤️"


# ==========================================
# 9. 예보 데이터 정리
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
# 10. 시간대별 예보 선택
# ==========================================

def get_time_forecast(day_data, slot, target_date):

    now = get_now()

    slots = {
        "아침": (6, 10, 9),
        "정오": (11, 14, 12),
        "저녁": (17, 20, 18)
    }

    start, end, target = slots[slot]

    available = []

    for time_key, values in day_data.items():

        hour = int(time_key[:2])
        minute = int(time_key[2:])

        if not start <= hour <= end:
            continue

        if "TMP" not in values:
            continue

        forecast_datetime = datetime(
            target_date.year,
            target_date.month,
            target_date.day,
            hour,
            minute,
            tzinfo=KST
        )

        # 오늘은 이미 지난 시간 제외
        if target_date == now.date():
            if forecast_datetime <= now:
                continue

        available.append(
            (values, hour)
        )

    if not available:
        return None

    selected = min(
        available,
        key=lambda x: abs(x[1] - target)
    )

    return selected[0]


# ==========================================
# 11. 화면 제목
# ==========================================

st.title("☁️ 오늘의 날씨")

st.markdown(
    "### 날씨를 확인하고 오늘 하루를 준비해 보세요! 🌷"
)

st.write("")

# ==========================================
# 12. 지역 선택
# ==========================================

col1, col2 = st.columns([3, 1])

with col1:

    region = st.selectbox(
        "📍 지역 선택",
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

st.write("")

# ==========================================
# 13. 날씨 데이터 불러오기
# ==========================================

current = None
forecast = None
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
# 14. 현재 날씨
# ==========================================

st.header("🌈 지금 이 순간")

if current:

    temp = current.get("T1H", "--")
    humidity = current.get("REH", "--")
    rain = current.get("RN1", "--")

    st.markdown(
        f"""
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
        """,
        unsafe_allow_html=True
    )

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
# 15. 오늘 최저 및 최고 기온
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

if min_temp == "--" or max_temp == "--":
    st.caption(
        "최저·최고 기온은 기상청 예보 자료가 발표되면 표시됩니다."
    )


# ==========================================
# 16. 3일간의 날씨
# ==========================================

st.write("")

st.header("🗓️ 앞으로 3일간의 날씨")

st.caption(
    "아침 · 정오 · 저녁의 시간대별 기온과 날씨를 확인해 보세요."
)

if forecast:

    day_names = ["오늘", "내일", "모레"]

    for day_offset in range(3):

        target_date = today + timedelta(days=day_offset)

        date_key = target_date.strftime("%Y%m%d")

        day_data = forecast.get(date_key, {})

        day_min = daily_temp.get(date_key, {}).get("TMN", "--")
        day_max = daily_temp.get(date_key, {}).get("TMX", "--")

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

                values = get_time_forecast(
                    day_data,
                    slot,
                    target_date
                )

                with columns[index]:

                    if values:

                        temp = values.get("TMP", "--")
                        sky = values.get("SKY", "1")
                        pty = values.get("PTY", "0")
                        pop = values.get("POP", "--")
                        reh = values.get("REH", "--")

                        weather, emoji = get_weather_info(
                            sky,
                            pty
                        )

                        st.markdown(
                            f"""
                            <div style="
                                background:#F0F5FF;
                                border-radius:18px;
                                padding:16px 8px;
                                text-align:center;
                                min-height:205px;
                            ">
                                <div style="
                                    font-size:17px;
                                    color:#627D9F;
                                    font-weight:700;
                                ">
                                    {slot}
                                </div>

                                <div style="font-size:38px;">
                                    {emoji}
                                </div>

                                <div style="
                                    font-size:34px;
                                    font-weight:800;
                                    color:#456C9E;
                                ">
                                    {temp}°
                                </div>

                                <div style="
                                    color:#627D9F;
                                    font-size:14px;
                                ">
                                    {weather}
                                </div>

                                <hr style="
                                    border:0;
                                    border-top:1px solid #DCE5F2;
                                ">

                                <div style="
                                    color:#8295B0;
                                    font-size:12px;
                                ">
                                    ☔ 강수확률 {pop}%
                                </div>

                                <div style="
                                    color:#8295B0;
                                    font-size:12px;
                                ">
                                    💧 습도 {reh}%
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                    else:

                        st.markdown(
                            f"""
                            <div style="
                                background:#F3F4F8;
                                border-radius:18px;
                                padding:16px 8px;
                                text-align:center;
                                min-height:205px;
                            ">
                                <div style="
                                    font-size:17px;
                                    color:#8290A5;
                                    font-weight:700;
                                ">
                                    {slot}
                                </div>

                                <div style="font-size:38px;">
                                    🌥️
                                </div>

                                <div style="
                                    font-size:14px;
                                    color:#8290A5;
                                ">
                                    예보 자료 없음
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

else:

    st.warning(
        "기상청 예보 자료를 불러오지 못했습니다."
    )

    if forecast_error:
        st.caption(f"오류 내용: {forecast_error}")


# ==========================================
# 17. 안내 문구
# ==========================================

st.write("")

st.markdown(
    """
    <div class="footer">
        ☁️ 오늘의 날씨 웹앱<br>
        기상청 단기예보 조회서비스 활용<br>
        자료 제공: 기상청 · 공공데이터포털
    </div>
    """,
    unsafe_allow_html=True
)
