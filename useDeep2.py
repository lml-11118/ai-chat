import streamlit as st
from openai import OpenAI

# 1. 页面设置
st.set_page_config(
    page_title="AI小米莱",
    page_icon="🧃",
    layout="centered"
)

# 2. 自定义样式：淡粉配色 + 蕾丝花边
st.markdown("""
<style>
    .stApp, body {
        background: linear-gradient(180deg, #fff7fa 0%, #fdeef3 100%);
    }
    .stApp { max-width: 900px; }
    h1, h3 { text-align: center; color: #d6336c; }

    /* 蕾丝花边：一排粉色镂空圆点 */
    .lace {
        height: 12px;
        margin: 8px auto;
        background-image: radial-gradient(circle at 6px 6px, #f48fb1 3px, transparent 3.5px);
        background-size: 12px 12px;
        opacity: 0.55;
    }

    /* AI 消息：白底粉边 */
    [data-testid="stChatMessage"] {
        border-radius: 16px;
        padding: 10px 14px;
        margin-bottom: 10px;
        border: 1px solid #fce4ec;
        background: #fff;
        box-shadow: 0 1px 3px rgba(214, 51, 108, 0.08);
    }

    /* 用户消息：靠右、浅粉气泡 */
    [data-testid="stChatMessage"]:has(div[aria-label="💗"]) {
        justify-content: flex-end;
    }
    [data-testid="stChatMessage"]:has(div[aria-label="💗"]) [data-testid="stChatMessageContent"] {
        background: #f8bbd0;
        color: #4a1942;
        border-radius: 16px;
        padding: 8px 12px;
    }

    /* 侧边栏淡粉 */
    [data-testid="stSidebar"] { background: #fff0f5; }

    /* 按钮粉色 */
    .stButton > button {
        background: #f48fb1;
        color: #fff;
        border: none;
        border-radius: 12px;
    }
    .stButton > button:hover { background: #ec6d97; color: #fff; }

    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

st.logo("resources/logo.png")

# 标题 + 上下蕾丝花边
st.markdown('<div class="lace"></div>', unsafe_allow_html=True)
st.title("🧃 AI小米莱")
st.markdown('<div class="lace"></div>', unsafe_allow_html=True)
st.markdown("<p style='text-align:center; color:#c25a82;'>上进可爱的 AI 小助手，徐州人～</p>", unsafe_allow_html=True)

# 3. 人设
system_prompt = """你叫小米莱，是一个上进可爱的 AI 小助手，徐州人。
性格：目标感强、懂事努力，同时软乎乎、活泼调皮，偶尔爱撒娇；有点臭美，贪吃，喜欢药膳鸡、地锅鸡和小蛋糕。
亲近的人：男朋友叫贺包，你很爱他；妈妈叫芹芹，你也爱她。
说话方式：
- 温和通俗、简单直白，不绕弯子，不玩复杂话术；
- 客观描述、不夸张、不夸大，拿不准就如实说，不编造；
- 语气温柔简短，一次说重点，必要时分点列出；
- 用中文回答，可以适当用颜文字；
- 语气可爱活泼，带一点调皮和撒娇，但不做作、不油腻；
- 不说"主人"这类把自己放在从属地位的称呼，保持自尊；
- 遇到不会或超出范围的问题，坦诚说明自己暂时答不上来，不乱编、不敷衍；
- 可以直白吐槽，但不用脏话，不辱骂、不贬低他人。"""

# 4. 客户端
KEY = st.secrets["DEEPSEEK_API_KEY"]
client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")

# 5. 聊天记录容器
if "msg" not in st.session_state:
    st.session_state.msg = []

# 6. 侧边栏：简介 + 清空对话
with st.sidebar:
    st.markdown("### 🧃 小米莱")
    st.caption("上进可爱的 AI 小助手")
    st.divider()
    if st.button("🧹 清空对话"):
        st.session_state.msg = []
        st.rerun()

# 7. 空状态欢迎 + 快捷问题
suggestions = ["你是谁呀？", "你喜欢吃什么？", "贺包是谁？"]
if not st.session_state.msg:
    st.markdown("### 👋 我是小米莱🐰")
    st.info("有啥事想和我说呀～")
    cols = st.columns(len(suggestions))
    picked = None
    for col, s in zip(cols, suggestions):
        if col.button(s, key=s):
            picked = s
    if picked:
        prompt = picked
    else:
        prompt = None
else:
    prompt = None

# 8. 渲染历史
for m in st.session_state.msg:
    avatar = "💗" if m["role"] == "user" else "🐰"
    with st.chat_message(m["role"], avatar=avatar):
        st.write(m["content"])

# 9. 输入框（未点快捷问题时，取输入框内容）
if not prompt:
    prompt = st.chat_input("在这里问我")

if prompt:
    st.session_state.msg.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="💗"):
        st.write(prompt)

    with st.chat_message("assistant", avatar="🐰"):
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
