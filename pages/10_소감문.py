
import streamlit as st
from openai import OpenAI

# =====================================
# 페이지 설정
# =====================================
st.set_page_config(
    page_title="소감문 작성 도우미",
    page_icon="✍️",
    layout="centered"
)

# =====================================
# 디자인
# =====================================
st.markdown("""
<style>
.stApp {
    background-color: #F8F9FC;
}
.main-title {
    text-align: center;
    font-size: 34px;
    font-weight: 800;
    color: #394B68;
    margin-bottom: 5px;
}
.sub-title {
    text-align: center;
    color: #8290A5;
    font-size: 15px;
    margin-bottom: 30px;
}
.section-title {
    font-size: 20px;
    font-weight: 700;
    color: #394B68;
}
div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# =====================================
# 단어 데이터
# =====================================
word_categories = {
    "📚 배움과 깨달음": [
        "통찰",
        "관점",
        "재고",
        "내면화",
        "자각"
    ],
    "🌱 성장과 변화": [
        "성찰",
        "도약",
        "확장",
        "함양",
        "터닝포인트"
    ],
    "💭 감정과 태도": [
        "경외감",
        "여운",
        "귀감",
        "감화",
        "숙연해지다"
    ],
    "🚀 다짐과 미래": [
        "원동력",
        "밑거름",
        "지향하다",
        "정진하다",
        "실천"
    ]
}

word_meanings = {
    "통찰": "깊이 이해하고 꿰뚫어 보는 것",
    "관점": "세상을 바라보는 태도나 방향",
    "재고": "어떤 일을 다시 깊이 생각하는 것",
    "내면화": "배운 내용을 자기 것으로 받아들이는 것",
    "자각": "스스로 깨닫는 것",
    "성찰": "자신의 마음과 행동을 돌아보는 것",
    "도약": "더 높은 단계로 발전하는 것",
    "확장": "생각이나 경험의 폭이 넓어지는 것",
    "함양": "능력이나 품성을 기르는 것",
    "터닝포인트": "방향이 바뀌는 중요한 계기",
    "경외감": "공경하면서 두려워하는 마음",
    "여운": "일이 끝난 뒤에도 남는 감동이나 생각",
    "귀감": "본보기가 되는 모범",
    "감화": "좋은 영향을 받아 생각이나 감정이 변하는 것",
    "숙연해지다": "엄숙하고 고요한 마음이 드는 것",
    "원동력": "어떤 일을 해나가는 힘의 근원",
    "밑거름": "어떤 일을 이루는 바탕",
    "지향하다": "어떤 목표를 향해 나아가는 것",
    "정진하다": "마음을 다해 힘써 나아가는 것",
    "실천": "생각한 것을 실제 행동으로 옮기는 것"
}

# =====================================
# 단어 선택 제한
# =====================================
def limit_selection(word):
    key = "word_" + word

    if st.session_state[key]:
        selected_count = sum(
            1 for w in word_meanings
            if st.session_state.get("word_" + w, False)
        )

        if selected_count > 15:
            st.session_state[key] = False
            st.session_state["selection_warning"] = True
        else:
            st.session_state["selection_warning"] = False


# =====================================
# GPT 소감문 생성 함수
# =====================================
def generate_review(
    client,
    education,
    char_count,
    selected_words,
    personal_feeling
):
    words_text = ", ".join(selected_words)

    prompt = f"""
너는 고등학생의 학교 교육 소감문 작성을 도와주는 글쓰기 도우미야.

다음 정보를 바탕으로 자연스러운 소감문을 작성해 줘.

[교육명]
{education}

[목표 글자 수]
공백 포함 약 {char_count}자

[반드시 포함해야 하는 단어]
{words_text}

[사용자가 직접 작성한 소감]
{personal_feeling if personal_feeling.strip() else "별도로 입력한 소감 없음"}

[작성 조건]

1. 고등학생이 직접 작성한 것처럼 자연스럽고 현실적인 문체를 사용해.
2. 지나치게 어려운 표현이나 어색한 문어체는 피해야 해.
3. 사용자가 작성한 소감이 있다면 그 내용을 가장 중요하게 반영해.
4. 사용자가 입력하지 않은 구체적인 경험이나 사실을 지어내지 마.
5. 선택한 단어를 하나도 빠뜨리지 말고 모두 자연스럽게 문장에 포함해.
6. 단어를 억지로 나열하지 말고 교육 내용과 연결해서 활용해.
7. 교육의 목적과 주제에 어울리는 내용을 작성해.
8. 처음에는 교육을 듣게 된 내용이나 배경을 간단하게 소개해.
9. 중간에는 교육을 통해 배운 점과 느낀 점을 작성해.
10. 마지막에는 앞으로의 다짐이나 실천할 점을 작성해.
11. 불필요한 제목, 인사말, 설명은 작성하지 마.
12. 전체 글자 수는 공백 포함 약 {char_count}자를 목표로 해.
13. 같은 표현을 반복하지 말고 문장 흐름을 자연스럽게 만들어.
14. 단어의 뜻에 맞지 않는 문맥에서는 사용하지 말고 자연스럽게 문장을 구성해.

소감문 본문만 출력해 줘.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "너는 자연스러운 한국어 글쓰기를 돕는 교육 소감문 작성 전문가야."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.7,
        max_tokens=min(4000, max(800, char_count * 3))
    )

    return response.choices[0].message.content.strip()


# =====================================
# 메인 화면
# =====================================
st.markdown(
    '<div class="main-title">✍️ 소감문 작성 도우미</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">교육을 통해 느낀 점을 자연스러운 글로 완성해 보세요.</div>',
    unsafe_allow_html=True
)

st.divider()

# =====================================
# 교육명 입력
# =====================================
st.markdown('<p class="section-title">📖 1. 어떤 교육을 들었나요?</p>',
            unsafe_allow_html=True)

education = st.text_input(
    "교육명",
    placeholder="예: 학교폭력 예방교육, 장애인식 개선교육",
    label_visibility="collapsed"
)

# =====================================
# 글자 수 입력
# =====================================
st.markdown('<p class="section-title">📝 2. 원하는 글자 수를 입력해 주세요.</p>',
            unsafe_allow_html=True)

char_count = st.number_input(
    "글자 수 (공백 포함)",
    min_value=50,
    max_value=5000,
    value=500,
    step=50
)

# =====================================
# 단어 선택
# =====================================
st.divider()

st.markdown('<p class="section-title">💡 3. 소감문에 넣을 단어를 선택해 주세요.</p>',
            unsafe_allow_html=True)

st.caption("최소 5개부터 최대 15개까지 선택할 수 있어요.")

for category, words in word_categories.items():

    with st.expander(category, expanded=True):

        for word in words:
            st.checkbox(
                f"{word}  -  {word_meanings[word]}",
                key="word_" + word,
                on_change=limit_selection,
                args=(word,)
            )

selected_words = [
    word for word in word_meanings
    if st.session_state.get("word_" + word, False)
]

# =====================================
# 선택 개수 표시
# =====================================
st.divider()

st.markdown("**현재 선택한 단어**")

st.progress(len(selected_words) / 15)

st.markdown(
    f"### {len(selected_words)} / 15개 선택"
)

if selected_words:
    st.write(" · ".join(selected_words))

if st.session_state.get("selection_warning", False):
    st.warning("단어는 최대 15개까지 선택할 수 있어요.")

if len(selected_words) < 5:
    st.info(f"단어를 {5 - len(selected_words)}개 더 선택해 주세요.")

# =====================================
# 간단한 소감 입력
# =====================================
st.divider()

st.markdown('<p class="section-title">💬 4. 간단하게 느낀 점을 적어주세요.</p>',
            unsafe_allow_html=True)

st.caption("선택 사항이에요. 입력하지 않아도 소감문을 작성할 수 있어요.")

personal_feeling = st.text_area(
    "간단한 소감",
    placeholder="예: 교육을 들으면서 평소에 생각하지 못했던 부분을 새롭게 알게 되었다. 앞으로는 주변 사람들을 더 배려해야겠다고 생각했다.",
    height=130
)

# =====================================
# GPT API 연결 및 생성
# =====================================
st.divider()

generate_clicked = st.button(
    "✨ 소감문 작성하기",
    use_container_width=True,
    type="primary"
)

regenerate_clicked = False

if "review" in st.session_state:
    regenerate_clicked = st.button(
        "🔄 소감문 다시 작성하기",
        use_container_width=True
    )

if generate_clicked or regenerate_clicked:

    if not education.strip():
        st.error("교육명을 입력해 주세요.")

    elif len(selected_words) < 5:
        st.error("단어를 최소 5개 선택해 주세요.")

    elif len(selected_words) > 15:
        st.error("단어는 최대 15개까지 선택할 수 있어요.")

    else:
        try:
            api_key = st.secrets["gpt_api"]

            client = OpenAI(api_key=api_key)

            with st.spinner("소감문을 작성하고 있어요... ✍️"):

                result = generate_review(
                    client=client,
                    education=education,
                    char_count=int(char_count),
                    selected_words=selected_words,
                    personal_feeling=personal_feeling
                )

            st.session_state["review"] = result

        except KeyError:
            st.error(
                "API 키를 찾을 수 없어요. "
                "Streamlit Secrets에 gpt_api가 등록되어 있는지 확인해 주세요."
            )

        except Exception as e:
            st.error(f"소감문 작성 중 오류가 발생했어요: {e}")

# =====================================
# 결과 표시 및 수정
# =====================================
if "review" in st.session_state:

    st.divider()

    st.markdown(
        '<p class="section-title">📄 5. 완성된 소감문</p>',
        unsafe_allow_html=True
    )

    st.caption("아래 입력창에서 원하는 대로 직접 수정할 수 있어요.")

    edited_review = st.text_area(
        "소감문 수정하기",
        value=st.session_state["review"],
        height=350,
        key="edited_review"
    )

    # 수정된 내용 저장
    st.session_state["review"] = edited_review

    # 글자 수 표시
    st.markdown(
        f"**현재 글자 수: {len(edited_review)}자 (공백 포함)**"
    )

    # 복사용 영역
    st.markdown("### 📋 소감문 복사하기")

    st.caption(
        "아래 소감문 오른쪽 위의 복사 아이콘을 누르면 복사할 수 있어요."
    )

    st.code(
        edited_review,
        language=None
    )

    # 다운로드 기능
    st.download_button(
        label="📥 소감문 다운로드",
        data=edited_review,
        file_name="교육_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    # 초기화
    if st.button("🗑️ 처음부터 다시 작성하기",
                 use_container_width=True):

        for word in word_meanings:
            st.session_state["word_" + word] = False

        for key in ["review", "edited_review"]:
            if key in st.session_state:
                del st.session_state[key]

        st.session_state["selection_warning"] = False

        st.rerun()

st.divider()

st.caption("💙 나의 생각과 배움을 기록하는 소감문 작성 도우미")
