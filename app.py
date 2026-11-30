"""실습 13.3 - 서울 공공자전거 대여소 현황 앱 (Streamlit).

실행:  streamlit run app.py
인증키: .env 에 SEOUL_API_KEY=발급받은키 를 적는다(.env.example 참고).
        Streamlit Community Cloud 에서는 Secrets 칸에 SEOUL_API_KEY = "발급받은키" 를 적는다.
        키가 없으면 sample 키로 대여소 5곳만 받는다.
"""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv

from bike_api import SAMPLE_KEY, BikeApiError, fetch_stations, search, summarize

# ===================== 학생이 바꿔 볼 값 =====================
APP_TITLE = "지금 따릉이 남은 대여소 찾기"
APP_LIMITS = [
    "표의 자전거 수는 서울시 API에 마지막으로 요청한 시각의 값이며, 이후 변할 수 있다.",
    "이 화면은 AI 예측을 하지 않고 서울시 API 응답값을 표시한다.",
    "검색 결과는 이름과 현재 자전거 수만 보여 주며, 실제 도착 시 대여 가능을 보장하지 않는다.",
]
# ============================================================

st.set_page_config(page_title=APP_TITLE, page_icon="🚲")
st.title(APP_TITLE)

load_dotenv(Path(__file__).parent / ".env")       # .env 의 값을 환경변수로 읽는다
key = os.getenv("SEOUL_API_KEY") or SAMPLE_KEY   # 키가 없으면 5곳만 받는다


@st.cache_data(ttl=60)  # 1분 동안은 API를 다시 호출하지 않는다
def load(api_key: str):
    return fetch_stations(api_key), datetime.now(ZoneInfo("Asia/Seoul"))


if st.button("새로 받기"):
    load.clear()

try:
    df, fetched_at = load(key)
except BikeApiError as exc:
    st.error(f"데이터를 받지 못했다. {exc}")
    st.stop()

if key == SAMPLE_KEY:
    st.warning("인증키가 없어 sample 키로 대여소 5곳만 받았다.")

word = st.text_input("대여소 이름 검색 (예: 합정역)", help="대여소 이름만 적는다. 이름·전화번호 같은 개인정보는 적지 않는다.")
found = search(df, word)
zero_only = st.checkbox("남은 자전거가 0대인 대여소만 보기")
shown = found[found["남은 자전거"] == 0] if zero_only else found

cols = st.columns(3)
for col, (label, value) in zip(cols, summarize(shown).items()):
    col.metric(label, value)

if shown.empty:
    st.info("조건에 맞는 대여소가 없습니다.")
else:
    st.dataframe(shown[["대여소", "남은 자전거", "거치대 수"]], hide_index=True, width="stretch")
    st.map(shown, latitude="lat", longitude="lon", size=30)

st.caption(f"받은 시각: {fetched_at:%Y-%m-%d %H:%M:%S} (한국 시각)")
st.caption("출처: 서울 열린데이터광장, 서울시 공공자전거 실시간 대여정보")
with st.expander("이 화면의 한계"):
    for line in APP_LIMITS:
        st.write("- " + line)
