
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote
from html import escape

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="오늘의 날씨",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")

API_URL = (
    "https://apis.data.go.kr/"
    "1360000/VilageFcstInfoService_2.0"
)

REGIONS = {
    "서울특별시": (60, 127),
    "부산광역시": (98, 76),
    "대구광역시": (89, 90),
    "인천광역시": (55, 124),
    "광주광역시": (58, 74),
    "대전광역시": (67, 100),
    "울산광역시": (102, 84),
    "세종특별자치시": (66, 103),
    "경기도": (60, 120),
    "강원특별자치도": (73, 134),
    "충청북도": (69, 107),
    "충청남도": (55, 100),
    "전북특별자치도": (63, 89),
    "전라남도": (51, 67),
    "경상북도": (89, 91),
    "경상남도": (91, 77),
    "제주특별자치도": (52, 38)
}


def get_now():
    return datetime.now(KST)


# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg,
        #F7F9FF,
        #FDF7FC,
        #F2F8FF
    );
}

.main .block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #526B91;
}

div[data-testid="stSelectbox"] {
    background: white;
    border-radius: 14px;
    padding: 8px;
}

.weather-card {
    background: rgba(255,255,255,0.92);
    border: 1px solid #E7ECF6;
    border-radius: 22px;
    padding: 20px;
    box-shadow: 0 5px 18px rgba(110,130,170,0.08);
    margin-bottom: 14px;
}

.current-card {
    background: linear-gradient(
        135deg,
        #FFFFFF,
        #EDF4FF
    );
    border: 1px solid #E1EAF8;
    border-radius: 25px;
    padding: 28px;
    text-align: center;
    box-shadow: 0 6px 20px rgba(110,130,170,0.08);
}

.day-title {
    color: #526B91;
    font-size: 21px;
    font-weight: 800;
    margin-bottom: 12px;
}

.slot-title {
    font-size: 18px;
    font-weight: 700;
    color: #647B9B;
}

.weather-temp {
    font-size: 36px;
    font-weight: 850;
    color: #456C9E;
    margin-top: 8px;
}

.weather-desc {
    color: #647B9B;
    font-size: 14px;
    margin-top: 3px;
}

.weather-info {
    color: #8295B0;
    font-size: 13px;
    margin-top: 8px;
}

.weather-time {
    color: #9AA9BD;
    font-size: 11px;
    margin-top: 6px;
}

.weather-divider {
    border: 0;
    border-top: 1px solid #E5ECF7;
    margin: 12px 0;
}

.small-info {
    color: #8295B0;
    font-size: 14px;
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
        "기상청 API 인증키를 찾을 수 없습니다. "
        "Streamlit Cloud Secrets에 kma_api를 등록했는지 확인해 주세요."
    )
    st.stop()


# ==========================================
# 4. 기상청 API 요청
# ==========================================

def request_kma(endpoint, params):

    url = f"{API_URL}/{endpoint}"

    params["serviceKey"] = API_KEY
    params["dataType"] = "JSON"

    try:
        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        header = (
            data.get("response", {})
            .get("header", {})
        )

        result_code = header.get("resultCode")

        if result_code not in ("00", "0", None):
            message = header.get(
                "resultMsg",
                "기상청 API 오류"
            )
            raise ValueError(message)

        body = (
            data.get("response", {})
            .get("body", {})
        )

        items = (
            body.get("items", {})
            .get("item", [])
        )

        return items

    except requests.exceptions.Timeout:
        raise ValueError("기상청 서버 응답 시간이 초과되었습니다.")

    except requests.exceptions.RequestException:
        raise ValueError("기상청 서버에 연결할 수 없습니다.")

    except ValueError:
        raise

    except Exception as e:
        raise ValueError(f"날씨 자료를 불러오지 못했습니다: {e}")


# ==========================================
# 5. 현재 관측 자료 기준 시간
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


# ==========================================
# 6. 단기예보 기준 시간
# ==========================================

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
# 7. 현재 날씨 가져오기
# ==========================================

@st.cache_data(ttl=600, show_spinner=False)
def get_current_weather(nx, ny):

    base = get_current_base_time()

    params = {
        "numOfRows": 100,
        "pageNo": 1,
        "base_date": base.strftime("%Y%m%d"),
        "base_time": base.strftime("%H%M"),
        "nx": nx,
        "ny": ny
    }

    items = request_kma(
        "getUltraSrtNcst",
        params
    )

    result = {}

    for item in items:
        result[item["category"]] = item["obsrValue"]

    return result


# ==========================================
# 8. 3일 예보 가져오기
# ==========================================

@st.cache_data(ttl=600, show_spinner=False)
def get_forecast(nx, ny):

    base = get_forecast_base_time()

    params = {
        "numOfRows": 1000,
        "pageNo": 1,
        "base_date": base.strftime("%Y%m%d"),
        "base_time": base.strftime("%H%M"),
        "nx": nx,
        "ny": ny
    }

    items = request_kma(
        "getVilageFcst",
        params
    )

    grouped = {}

    for item in items:

        date_key = item["fcstDate"]
        time_key = item["fcstTime"]
        category = item["category"]
        value = item["fcstValue"]

        if date_key not in grouped:
            grouped[date_key] = {}

        if time_key not in grouped[date_key]:
            grouped[date_key][time_key] = {}

        grouped[date_key][time_key][category] = value

    return grouped


# ==========================================
# 9. 날씨 상태와 아이콘
# ==========================================

def get_weather_info(sky, pty):

    try:
        sky = int(float(sky))
        pty = int(float(pty))
    except (ValueError, TypeError):
        sky = 1
        pty = 0

    if pty == 1:
        return "🌧️", "비"

    if pty == 2:
        return "🌨️", "비 또는 눈"

    if pty == 3:
        return "❄️", "눈"

    if pty == 4:
        return "🌦️", "소나기"

    if pty == 5:
        return "🌦️", "빗방울"

    if pty == 6:
        return "🌨️", "빗방울 또는 눈날림"

    if pty == 7:
        return "❄️", "눈날림"

    if sky == 1:
        return "☀️", "맑음"

    if sky == 3:
        return "🌤️", "구름 많음"

    if sky == 4:
        return "☁️", "흐림"

    return "🌥️", "날씨 정보 확인 중"


# ==========================================
# 10. 특정 시간에 가까운 예보 찾기
# ==========================================

def get_nearest_value(day_data, category, target_hour):

    candidates = []

    for time_key, values in day_data.items():

        if category not in values:
            continue

        hour = int(time_key[:2])
        minute = int(time_key[2:])

        distance = abs(
            (hour * 60 + minute) -
            (target_hour * 60)
        )

        candidates.append(
            (distance, hour, minute, values[category])
        )

    if not candidates:
        return None, None

    candidates.sort(key=lambda x: x[0])

    _, hour, minute, value = candidates[0]

    return value, f"{hour:02d}:{minute:02d}"


# ==========================================
# 11. 아침 / 정오 / 저녁 예보
# ==========================================

def get_time_forecast(day_data, slot, target_date):

    slots = {
        "아침": 9,
        "정오": 12,
        "저녁": 18
    }

    target_hour = slots[slot]

    temp, forecast_time = get_nearest_value(
        day_data,
        "TMP",
        target_hour
    )

    sky, _ = get_nearest_value(
        day_data,
        "SKY",
        target_hour
    )

    pty, _ = get_nearest_value(
        day_data,
        "PTY",
        target_hour
    )

    pop, _ = get_nearest_value(
        day_data,
        "POP",
        target_hour
    )

    reh, _ = get_nearest_value(
        day_data,
        "REH",
        target_hour
    )

    if temp is None:
        return None

    if sky is None:
        sky = 1

    if pty is None:
        pty = 0

    icon, description = get_weather_info(
        sky,
        pty
    )

    return {
        "temp": temp,
        "icon": icon,
        "description": description,
        "pop": pop,
        "reh": reh,
        "time": forecast_time
    }


# ==========================================
# 12. 최저 / 최고 기온
# ==========================================

def get_min_max(day_data):

    minimum, _ = get_nearest_value(
        day_data,
        "TMN",
        6
    )

    maximum, _ = get_nearest_value(
        day_data,
        "TMX",
        15
    )

    temperatures = []

    for values in day_data.values():

        if "TMP" in values:
            try:
                temperatures.append(
                    float(values["TMP"])
                )
            except ValueError:
                pass

    if minimum is None and temperatures:
        minimum = min(temperatures)

    if maximum is None and temperatures:
        maximum = max(temperatures)

    return minimum, maximum


# ==========================================
# 13. 숫자 표시
# ==========================================

def show_temperature(value):

    if value is None:
        return "--"

    try:
        return str(round(float(value)))
    except (ValueError, TypeError):
        return "--"


def show_percent(value):

    if value is None:
        return "--"

    try:
        return str(round(float(value)))
    except (ValueError, TypeError):
        return "--"


# ==========================================
# 14. 화면 제목
# ==========================================

st.markdown(
    "<h1 style='text-align:center;'>🌷 오늘의 날씨</h1>",
    unsafe_allow_html=True
)

st.markdown(
    """
    <p style="
        text-align:center;
        color:#8A9BB5;
        font-size:15px;
        margin-bottom:25px;
    ">
        오늘의 날씨를 확인하고, 앞으로의 날씨도 미리 살펴봐요 ☁️
    </p>
    """,
    unsafe_allow_html=True
)


# ==========================================
# 15. 지역 선택
# ==========================================

selected_region = st.selectbox(
    "📍 지역을 선택해 주세요",
    list(REGIONS.keys())
)

nx, ny = REGIONS[selected_region]

st.markdown(
    f"""
    <p style="
        text-align:center;
        color:#8295B0;
        font-size:14px;
    ">
        📍 {escape(selected_region)}의 날씨 정보
    </p>
    """,
    unsafe_allow_html=True
)


# ==========================================
# 16. 날씨 자료 불러오기
# ==========================================

try:

    with st.spinner("날씨 정보를 불러오는 중이에요..."):

        current_data = get_current_weather(nx, ny)

        forecast_data = get_forecast(nx, ny)

except Exception as e:

    st.error(f"날씨 정보를 불러오지 못했어요.\n\n{e}")

    st.info(
        "인증키가 올바른지, 공공데이터포털에서 "
        "기상청 단기예보 API 활용 신청이 승인되었는지 확인해 주세요."
    )

    st.stop()


# ==========================================
# 17. 현재 날씨 표시
# ==========================================

today = get_now().date()
today_key = today.strftime("%Y%m%d")

today_data = forecast_data.get(
    today_key,
    {}
)

current_temp = current_data.get("T1H")

if current_temp is None:
    current_temp, _ = get_nearest_value(
        today_data,
        "TMP",
        get_now().hour
    )

sky, _ = get_nearest_value(
    today_data,
    "SKY",
    get_now().hour
)

pty, _ = get_nearest_value(
    today_data,
    "PTY",
    get_now().hour
)

if sky is None:
    sky = 1

if pty is None:
    pty = current_data.get("PTY", 0)

current_icon, current_description = get_weather_info(
    sky,
    pty
)

minimum, maximum = get_min_max(today_data)

st.markdown(
    f"""
    <div class="current-card">
        <div style="
            font-size:19px;
            font-weight:700;
            color:#647B9B;
        ">
            현재 날씨
        </div>

        <div style="
            font-size:65px;
            margin:12px 0;
        ">
            {current_icon}
        </div>

        <div style="
            font-size:55px;
            font-weight:900;
            color:#456C9E;
        ">
            {show_temperature(current_temp)}°
        </div>

        <div style="
            font-size:17px;
            color:#647B9B;
            margin-top:5px;
        ">
            {current_description}
        </div>

        <div style="
            font-size:15px;
            color:#8295B0;
            margin-top:18px;
        ">
            최저 {show_temperature(minimum)}°
            &nbsp;&nbsp;|&nbsp;&nbsp;
            최고 {show_temperature(maximum)}°
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# ==========================================
# 18. 3일 예보 제목
# ==========================================

st.markdown(
    """
    <h2 style="
        text-align:center;
        margin-top:42px;
        margin-bottom:8px;
    ">
        📅 3일 날씨 예보
    </h2>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <p style="
        text-align:center;
        color:#8A9BB5;
        margin-bottom:25px;
    ">
        아침 · 정오 · 저녁 날씨를 확인해 보세요
    </p>
    """,
    unsafe_allow_html=True
)


# ==========================================
# 19. 3일 예보 카드 출력
# ==========================================

day_names = [
    "오늘",
    "내일",
    "모레"
]

slot_names = [
    "아침",
    "정오",
    "저녁"
]

columns = st.columns(3)

for index in range(3):

    target_date = today + timedelta(days=index)

    date_key = target_date.strftime("%Y%m%d")

    day_data = forecast_data.get(
        date_key,
        {}
    )

    with columns[index]:

        date_text = target_date.strftime("%m월 %d일")

        st.markdown(
            f"""
            <div class="weather-card">
                <div class="day-title">
                    {day_names[index]}
                </div>
                <div style="
                    color:#9AA9BD;
                    font-size:13px;
                ">
                    {date_text}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if not day_data:

            st.markdown(
                """
                <div class="weather-card"
                     style="text-align:center;">
                    <div style="font-size:38px;">🌥️</div>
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

            continue

        for slot in slot_names:

            result = get_time_forecast(
                day_data,
                slot,
                target_date
            )

            if result is None:

                st.markdown(
                    """
                    <div class="weather-card"
                         style="text-align:center;">
                        <div style="font-size:38px;">🌥️</div>
                        <div style="
                            font-size:14px;
                            color:#8290A5;
                        ">
                            해당 시간대 자료 없음
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                continue

            temp = show_temperature(result["temp"])
            icon = result["icon"]
            description = escape(result["description"])
            pop = show_percent(result["pop"])
            reh = show_percent(result["reh"])
            forecast_time = result["time"] or "--:--"

            # HTML을 실제 화면으로 렌더링
            card_html = f"""
            <div class="weather-card">

                <div class="slot-title">
                    {slot}
                </div>

                <div style="
                    font-size:38px;
                    margin-top:8px;
                ">
                    {icon}
                </div>

                <div class="weather-temp">
                    {temp}°
                </div>

                <div class="weather-desc">
                    {description}
                </div>

                <div class="weather-time">
                    예보 기준 시간 {forecast_time}
                </div>

                <hr class="weather-divider">

                <div class="weather-info">
                    ☔ 강수확률 {pop}%
                </div>

                <div class="weather-info">
                    💧 습도 {reh}%
                </div>

            </div>
            """

            st.markdown(
                card_html,
                unsafe_allow_html=True
            )


# ==========================================
# 20. 하단 안내
# ==========================================

st.markdown(
    """
    <div style="
        text-align:center;
        color:#A0AEC0;
        font-size:12px;
        margin-top:30px;
    ">
        🌷 기상청 단기예보 자료를 바탕으로 제공하는 날씨 정보입니다.
        <br>
        자료 발표 시각과 지역에 따라 예보가 달라질 수 있습니다.
    </div>
    """,
    unsafe_allow_html=True
)
