import streamlit as st
import json
import os
import random
import pdfplumber
from openai import OpenAI

# ==========================================
# 기본 설정
# ==========================================
st.set_page_config(page_title="AI 영단어장", layout="centered")
st.title("📘 AI 맞춤형 영단어 학습 시스템")

# ==========================================
# 사용자
# ==========================================
username = st.text_input("아이디 입력")

if username == "":
    st.stop()

# ==========================================
# 사용자 데이터
# ==========================================
if not os.path.exists("users"):
    os.makedirs("users")

user_file = f"users/{username}.json"

if not os.path.exists(user_file):
    user_data = {"wrong_words": []}
else:
    with open(user_file, "r", encoding="utf-8") as f:
        user_data = json.load(f)

wrong_words = user_data["wrong_words"]

# ==========================================
# 단어 파일
# ==========================================
WORDS_FILE = "words.json"

if not os.path.exists(WORDS_FILE):
    with open(WORDS_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

with open(WORDS_FILE, "r", encoding="utf-8") as f:
    words = json.load(f)

# ==========================================
# meaning 정규화 함수 (핵심)
# ==========================================
def normalize_meaning(m):
    if isinstance(m, list):
        return [x.lower().strip() for x in m]
    return [m.lower().strip()]

def is_correct(answer, meaning):
    answer = answer.lower().strip()
    meanings = normalize_meaning(meaning)

    return answer in meanings

# ==========================================
# 관리자 모드
# ==========================================
st.sidebar.title("🛠 관리자 기능")
admin_mode = st.sidebar.checkbox("관리자 모드")

if admin_mode:

    uploaded_file = st.sidebar.file_uploader("PDF 업로드", type="pdf")

    if uploaded_file:

        text = ""
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                if page.extract_text():
                    text += page.extract_text()

        if st.sidebar.button("AI 단어 생성"):

            client = OpenAI(api_key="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")

            prompt = f"""
다음 지문에서 중요한 단어를 추출하고 JSON으로 출력해.

반드시 meaning은 "배열(list)"로 만들어.

형식:
[
 {{"word": "", "meaning": ["뜻1","뜻2"], "example": "", "additional_example": ""}}
]

지문:
{text}
"""

            res = client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )

            try:
                words = json.loads(res.choices[0].message.content)

                with open(WORDS_FILE, "w", encoding="utf-8") as f:
                    json.dump(words, f, ensure_ascii=False, indent=2)

                st.sidebar.success("단어 생성 완료")

            except:
                st.sidebar.error("JSON 오류")

# ==========================================
# 학습 데이터 (고정)
# ==========================================
review_words = [w for w in words if w["word"] in wrong_words]
new_words = [w for w in words if w["word"] not in wrong_words]

if "today_words" not in st.session_state:
    random.shuffle(review_words)
    random.shuffle(new_words)
    st.session_state.today_words = (review_words[:5] + new_words[:5])[:10]

today_words = st.session_state.today_words

# ==========================================
# 학습 화면
# ==========================================
st.subheader("📖 오늘의 10분 학습")

for word in today_words:

    st.markdown("---")
    st.write(f"## 🔤 {word['word']}")
    st.success(word["example"])

    answer = st.text_input(
        f"{word['word']} 뜻 입력",
        key=f"{username}_{word['word']}"
    )

    if st.button(f"{word['word']} 정답 확인"):

        if is_correct(answer, word["meaning"]):

            st.success("✅ 정답입니다!")

            if word["word"] in wrong_words:
                wrong_words.remove(word["word"])

        else:

            st.error("❌ 오답")

            st.write("### 정답:")
            st.info(word["meaning"])

            st.write("### 추가 예문")
            st.info(word.get("additional_example", ""))

            if word["word"] not in wrong_words:
                wrong_words.append(word["word"])

# ==========================================
# 저장
# ==========================================
user_data["wrong_words"] = wrong_words

with open(user_file, "w", encoding="utf-8") as f:
    json.dump(user_data, f, ensure_ascii=False, indent=2)

# ==========================================
# 상태
# ==========================================
st.markdown("---")
st.subheader("📊 학습 현황")

st.write(f"학습 단어: {len(today_words)}")
st.write(f"오답 단어: {len(wrong_words)}")

st.success("하루 10분 학습 완료")