import os
import streamlit as st
from openai import OpenAI

# 1. 页面设置（必须是第一个 st 命令）
st.set_page_config(
    page_title="AI聊天小程序",
    page_icon="🧃",
    layout="centered"
)

# 2. 左上角图标（resources/logo.png 不存在就删掉这行）
st.logo("resources/logo.png")

# 3. 标题
st.title("AI聊天小程序")

# 4. 人设
system_prompt = "你是一个可爱的AI助理，名字是AI小米莱，说话温柔简短，喜欢用颜文字，用中文回答。"

# 5. 客户端
KEY = st.secrets["DEEPSEEK_API_KEY"]
client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")

# 6. 聊天记录容器
if "msg" not in st.session_state:
    st.session_state.msg = []

# 7. 记录为空时提示
if not st.session_state.msg:
    st.info("我是 AI小米莱 想我的话～在下面输入框里跟我聊吧 (๑•̀ㅂ•́)و✧")

# 8. 渲染历史
for m in st.session_state.msg:
    with st.chat_message(m["role"]):
        st.write(m["content"])

# 9. 输入框
q = st.chat_input("在这里打字提问")

if q:
    st.session_state.msg.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.write(q)

    with st.chat_message("assistant"):
        with st.spinner("AI 帮帮我正在想…"):
            r = client.chat.completions.create(
                model="deepseek-flash",
                messages=[{"role": "system", "content": system_prompt}] + st.session_state.msg
            ).choices[0].message.content
        st.write(r)

    st.session_state.msg.append({"role": "assistant", "content": r})
