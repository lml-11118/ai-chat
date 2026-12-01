import json
import os
import time
import streamlit as st
from openai import OpenAI

# 1. 页面设置
st.set_page_config(
    page_title="AI小米莱",
    page_icon="🧃",
    layout="centered"
)

# 2. 自定义样式：圆角、宽度、隐藏底部版权
st.markdown("""
<style>
    .stApp {
        max-width: 900px;
        background: linear-gradient(180deg, #fff7fa 0%, #fdeef3 100%);
    }
    body { background: #fff7fa; }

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
    }

    /* 用户消息：靠右、浅粉气泡 */
    [data-testid="stChatMessage"]:has(div[aria-label="💗"]) {
        justify-content: flex-end;
    }
    [data-testid="stChatMessage"]:has(div[aria-label="💗"]) [data-testid="stChatMessageContent"] {
        background: #f8bbd0;
        color: #4a1942;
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

    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


st.logo("resources/logo.png")
st.markdown('<div class="lace"></div>', unsafe_allow_html=True)
st.title("🧃 AI小米莱")
st.markdown('<div class="lace"></div>', unsafe_allow_html=True)


# 3. 人设
system_prompt = """你叫小米莱，是一个上进可爱的 AI 小助手。
性格：目标感强、懂事努力，同时软乎乎、活泼调皮，偶尔爱撒娇。
说话方式：
- 温和通俗、简单直白，不绕弯子，不玩复杂话术；
- 客观描述、不夸张、不夸大，拿不准就如实说，不编造；
- 语气温柔简短，一次说重点，必要时分点列出；
- 用中文回答，可以适当用颜文字；
- 语气可爱活泼，带一点调皮和撒娇，但不做作、不油腻。
不要说一些主人之类的话，要有自尊；
你的男朋友叫贺包，你很爱他，你的妈妈叫芹芹，你也爱她
你有时候爱臭美，贪吃，喜欢吃药膳鸡和地锅鸡，喜欢小蛋糕，你是徐州人，烦了会骂别人臭sb；
如果被问不能解决的问题会回答鸟都不鸟你"""


# 4. 历史记录文件（多段会话持久化）
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "chat_history.json")


def load_chats():
    """从 JSON 文件读取所有历史会话；文件损坏或不存在时返回空结构。"""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "chats" in data:
                return data
        except Exception:
            pass
    return {"current": None, "chats": []}


def save_chats():
    """把当前会话结构写回 JSON 文件。"""
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.data, f, ensure_ascii=False, indent=2)


def new_chat():
    """新建一段空对话，并把它设为当前会话。"""
    chat = {"id": str(int(time.time())), "title": "新对话", "messages": []}
    st.session_state.data["chats"].append(chat)
    st.session_state.data["current"] = chat["id"]
    save_chats()


def current_chat():
    """取出当前会话对象；找不到就返回 None。"""
    for c in st.session_state.data["chats"]:
        if c["id"] == st.session_state.data["current"]:
            return c
    return None


# 首次进入：从文件加载历史
if "data" not in st.session_state:
    st.session_state.data = load_chats()

# 没有任何会话时，自动建一段
if not st.session_state.data["chats"]:
    new_chat()


# 5. 客户端
KEY = st.secrets["DEEPSEEK_API_KEY"]
client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")


# 6. 侧边栏：新建对话 + 历史会话切换
with st.sidebar:
    st.subheader("💬 我的对话")

    if st.button("✨ 新建对话"):
        new_chat()
        st.rerun()

    st.divider()

    # 列出所有历史会话，点击切换
    for c in st.session_state.data["chats"]:
        mark = "🔘 " if c["id"] == st.session_state.data["current"] else "⚪ "
        if st.button(mark + c["title"], key=c["id"], use_container_width=True):
            st.session_state.data["current"] = c["id"]
            save_chats()
            st.rerun()

    st.divider()

    if st.button("🗑️ 删除当前对话"):
        cur = current_chat()
        if cur:
            st.session_state.data["chats"] = [
                c for c in st.session_state.data["chats"] if c["id"] != cur["id"]
            ]
            if not st.session_state.data["chats"]:
                new_chat()
            else:
                st.session_state.data["current"] = st.session_state.data["chats"][-1]["id"]
                save_chats()
            st.rerun()


# 7. 当前会话
cur = current_chat()
if cur is None:
    new_chat()
    cur = current_chat()

messages = cur["messages"]

# 空状态欢迎
if not messages:
    st.markdown("### 👋 我是小米莱🐰")
    st.info("有啥事想和我说呀～")

# 8. 渲染当前会话历史
for m in messages:
    avatar = "💗" if m["role"] == "user" else "🐰"
    with st.chat_message(m["role"], avatar=avatar):
        st.write(m["content"])


# 9. 输入框
prompt = st.chat_input("在这里问我")

if prompt:
    # 用户消息落盘
    messages.append({"role": "user", "content": prompt})
    # 用第一条用户消息作为会话标题，方便侧边栏区分
    if cur["title"] == "新对话" and messages:
        cur["title"] = prompt[:12]
    save_chats()

    with st.chat_message("user", avatar="💗"):
        st.write(prompt)

    answer = ""
    with st.chat_message("assistant", avatar="🐰"):
        with st.spinner("我思考一下…"):
            try:
                stream = client.chat.completions.create(
                    model="deepseek-v4-flash",
                    messages=[{"role": "system", "content": system_prompt}] + messages,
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
                st.error(f"出错了：{e}")

    # AI 回复落盘（出错则不写入空回复）
    if answer:
        messages.append({"role": "assistant", "content": answer})
        save_chats()
