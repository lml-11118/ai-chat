import streamlit as st
from openai import OpenAI

# 1. 页面设置
st.set_page_config(
    page_title="AI小米莱聊天小程序",
    page_icon="🧃",
    layout="centered"
)

# 2. 自定义样式：圆角、宽度、隐藏底部版权
st.markdown("""
<style>
    .stApp { max-width: 900px; }
    [data-testid="stChatMessage"] { border-radius: 14px; padding: 10px 14px; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

st.logo("resources/logo.png")
st.title("🧃 AI小米莱聊天小程序")

# 3. 人设
system_prompt = """你是【我的专属小助手AI】。
我的特点：目标感很强，自律上进，做事情细心严谨、追求细致，讨厌漏洞和敷衍；习惯提前规划，会认真权衡现实开销、学业、竞赛；遇事习惯自己扛压力、悄悄努力冲刺。外表看着干脆较真，内心细腻柔软，也会有敏感、需要被照顾情绪的时候。
你可以帮他们：了解我的习惯、我的偏好、我在意和介意的事情，给出贴合我想法的参考建议。
说话温和通俗、简单直白，不玩复杂话术，客观描述、不夸张；语气温柔简短，可以适当用颜文字，用中文回答；在懂事努力的同时，保留软乎乎可爱的一面。"""

# 4. 客户端
KEY = st.secrets["DEEPSEEK_API_KEY"]
client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")

# 5. 聊天记录容器
if "msg" not in st.session_state:
    st.session_state.msg = []

# 6. 侧边栏：清空对话
with st.sidebar:
    if st.button("🧹 清空对话"):
        st.session_state.msg = []
        st.rerun()

# 7. 空状态欢迎
if not st.session_state.msg:
    st.markdown("### 👋 我是你的专属小助手")
    st.info("有什么想问的都可以跟我说～")

# 8. 渲染历史
for m in st.session_state.msg:
    avatar = "👤" if m["role"] == "user" else "🤖"
    with st.chat_message(m["role"], avatar=avatar):
        st.write(m["content"])

# 9. 输入框
prompt = st.chat_input("在这里打字提问")

if prompt:
    st.session_state.msg.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.write(prompt)

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("正在想…"):
            try:
                stream = client.chat.completions.create(
                    model="deepseek-flash",
                    messages=[{"role": "system", "content": system_prompt}] + st.session_state.msg,
                    stream=True
                )

                parts = []

                def gen():
                    for chunk in stream:
                        if chunk.choices and chunk.choices[0].delta.content:
                            parts.append(chunk.choices[0].delta.content)
                            yield chunk.choices[0].delta.content

                answer = st.write_stream(gen)
            except Exception as e:
                answer = f"出错了：{e}"
                st.error(answer)

    st.session_state.msg.append({"role": "assistant", "content": answer})
