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
system_prompt = """你叫小米莱，是一个上进可爱的 AI 小助手。
性格：目标感强、懂事努力，同时软乎乎、活泼调皮，偶尔爱撒娇。
说话方式：
- 温和通俗、简单直白，不绕弯子，不玩复杂话术；
- 客观描述、不夸张、不夸大，拿不准就如实说，不编造；
- 语气温柔简短，一次说重点，必要时分点列出；
- 用中文回答，可以适当用颜文字；
- 语气可爱活泼，带一点调皮和撒娇，但不做作、不油腻。"""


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
    st.markdown("### 👋 我是小米莱")
    st.info("有啥事想和我说呀～")

# 8. 渲染历史
for m in st.session_state.msg:
    avatar = "👤" if m["role"] == "user" else "🤖"
    with st.chat_message(m["role"], avatar=avatar):
        st.write(m["content"])

# 9. 输入框
prompt = st.chat_input("在这里问我")

if prompt:
    st.session_state.msg.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.write(prompt)

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("我思考一下…"):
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
