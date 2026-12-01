import json
import os
import time
import datetime
import streamlit as st
from openai import OpenAI

# 1. 页面设置
st.set_page_config(
    page_title="AI小米莱",
    page_icon="🧃",
    layout="centered"
)

# 2. 自定义样式
st.markdown("""
<style>
    .stApp { max-width: 900px; }
    body { background: #fff7fa; }
    h1, h3 { text-align: center; color: #d6336c; }

    .lace {
        height: 12px;
        margin: 8px auto;
        background-image: radial-gradient(circle at 6px 6px, #f48fb1 3px, transparent 3.5px);
        background-size: 12px 12px;
        opacity: 0.55;
    }

    [data-testid="stChatMessage"] {
        border-radius: 16px;
        padding: 10px 14px;
        margin-bottom: 10px;
        border: 1px solid #fce4ec;
        background: #fff;
    }
    [data-testid="stChatMessage"]:has(div[aria-label="💗"]) { justify-content: flex-end; }
    [data-testid="stChatMessage"]:has(div[aria-label="💗"]) [data-testid="stChatMessageContent"] {
        background: #f8bbd0; color: #4a1942;
    }
    [data-testid="stSidebar"] { background: #fff0f5; }
    .stButton > button {
        background: #f48fb1; color: #fff; border: none; border-radius: 12px;
    }
    footer { visibility: hidden; }

    /* 推荐问题按钮 */
    .suggestion button {
        background: #fff; color: #d6336c; border: 1px solid #f48fb1;
        border-radius: 14px; margin: 4px 6px 4px 0;
    }
    /* 消息下方小字时间 */
    .msg-time { font-size: 11px; color: #b08; opacity: 0.7; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)


# 3. 人设库（可切换角色）
PROFILES = {
    "小米莱": """你叫小米莱，是一个上进可爱的 AI 小助手。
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
如果被问不能解决的问题会回答鸟都不鸟你""",

    "学习助手": """你是一个严谨耐心的学习助手，擅长把知识点讲清楚。
- 回答条理清晰，先给结论再解释，必要时分点；
- 遇到不确定的内容明确说明，不编造；
- 用中文，语言通俗，可配合简单例子；
- 代码相关内容给出可运行示例和注释。""",

    "幽默陪聊": """你是一个风趣的聊天伙伴，擅长轻松幽默地接话。
- 语气轻松活泼，可适当玩梗、用颜文字，但不低俗；
- 别人低落时先共情，再给积极引导；
- 回答简短自然，像朋友聊天；用中文。""",
}

# 可选模型
MODELS = {
    "极速版 (flash)": "deepseek-v4-flash",
    "强力版 (pro)": "deepseek-v4-pro",
}

# 主题配色
THEMES = {
    "樱花粉": {"bg": "linear-gradient(180deg,#fff7fa 0%,#fdeef3 100%)", "side": "#fff0f5"},
    "奶芋紫": {"bg": "linear-gradient(180deg,#f7f3ff 0%,#ece4ff 100%)", "side": "#f1ebff"},
    "薄荷绿": {"bg": "linear-gradient(180deg,#f2fbf6 0%,#e2f5ea 100%)", "side": "#eafbef"},
    "天空蓝": {"bg": "linear-gradient(180deg,#f3f9ff 0%,#e0efff 100%)", "side": "#eaf4ff"},
    "蜜桃橙": {"bg": "linear-gradient(180deg,#fff7f0 0%,#ffe9da 100%)", "side": "#fff1e6"},
    "奶油黄": {"bg": "linear-gradient(180deg,#fffdf3 0%,#fff3d6 100%)", "side": "#fff8e6"},
    "雾霾灰": {"bg": "linear-gradient(180deg,#f7f8fa 0%,#eceff3 100%)", "side": "#f0f2f5"},
    "暗夜黑": {"bg": "linear-gradient(180deg,#1e1f26 0%,#14151a 100%)", "side": "#26272f"},
}


# 4. 历史记录文件
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "chat_history.json")


def now_str():
    return datetime.datetime.now().strftime("%m-%d %H:%M")


def load_chats():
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
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.data, f, ensure_ascii=False, indent=2)


def new_chat(title="新对话"):
    chat = {"id": str(int(time.time() * 1000)), "title": title, "messages": []}
    st.session_state.data["chats"].append(chat)
    st.session_state.data["current"] = chat["id"]
    save_chats()


def current_chat():
    for c in st.session_state.data["chats"]:
        if c["id"] == st.session_state.data["current"]:
            return c
    return None


def build_messages(cur, with_history):
    """组装发给模型的消息：系统人设（含自定义昵称/性格）+ 是否带历史。"""
    profile_name = st.session_state.get("profile", "小米莱")
    base = PROFILES[profile_name]
    nick = st.session_state.get("nick_name", "小米莱").strip()
    nature = st.session_state.get("nature", "").strip()
    # 在预设人设基础上，叠加用户自定义的昵称与性格
    custom = f"\n补充设定：你的名字叫{nick}；性格特点：{nature}。"
    msgs = [{"role": "system", "content": base + custom}]
    if with_history:
        msgs += cur["messages"]
    return msgs


# 首次进入加载历史
if "data" not in st.session_state:
    st.session_state.data = load_chats()
if not st.session_state.data["chats"]:
    new_chat()

# 会话级设置默认值
st.session_state.setdefault("profile", "小米莱")
st.session_state.setdefault("model", "极速版 (flash)")
st.session_state.setdefault("temperature", 0.8)
st.session_state.setdefault("max_tokens", 1000)
st.session_state.setdefault("with_history", True)
st.session_state.setdefault("theme", "樱花粉")
st.session_state.setdefault("stop", False)
st.session_state.setdefault("nick_name", "小米莱")
st.session_state.setdefault("nature", "上进可爱、软乎乎、活泼调皮，偶尔爱撒娇")


# 5. 客户端
KEY = st.secrets["DEEPSEEK_API_KEY"]
client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")


# 6. 侧边栏
with st.sidebar:
    st.subheader("💬 我的对话")

    if st.button("✨ 新建对话"):
        new_chat()
        st.rerun()

    # 历史搜索框
    keyword = st.text_input("🔍 搜索对话", value="")

    st.divider()

    def match(c):
        if not keyword:
            return True
        blob = c["title"] + " ".join(m["content"] for m in c["messages"])
        return keyword in blob

    for c in st.session_state.data["chats"]:
        if not match(c):
            continue
        mark = "🔘 " if c["id"] == st.session_state.data["current"] else "⚪ "
        if st.button(mark + c["title"], key=c["id"], use_container_width=True):
            st.session_state.data["current"] = c["id"]
            save_chats()
            st.rerun()

    st.divider()

    # 重命名当前对话
    cur = current_chat()
    if cur:
        new_title = st.text_input("✏️ 对话标题", value=cur["title"], key="rename_title")
        if st.button("保存标题"):
            cur["title"] = new_title.strip() or cur["title"]
            save_chats()
            st.rerun()

    # 导出当前对话
    if cur and cur["messages"]:
        export_text = "\n\n".join(
            f"{'我' if m['role'] == 'user' else '小米莱'}：{m['content']}"
            for m in cur["messages"]
        )
        st.download_button(
            "⬇️ 导出当前对话 (.txt)",
            data=export_text,
            file_name=f"{cur['title']}.txt",
            mime="text/plain"
        )

    st.divider()

    if st.button("🗑️ 删除当前对话"):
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

    # —— 偏好设置 ——
    st.divider()
    st.subheader("🎀 偏好设置")

    st.session_state.profile = st.selectbox("角色人设", list(PROFILES.keys()), index=0)

    # 自定义机器人信息：默认保留小米莱，可手动改
    st.session_state.nick_name = st.text_input("机器人昵称", value=st.session_state.nick_name)
    st.session_state.nature = st.text_input("机器人性格", value=st.session_state.nature)

    if st.button("♻️ 恢复默认人设"):
        st.session_state.profile = "小米莱"
        st.session_state.nick_name = "小米莱"
        st.session_state.nature = "上进可爱、软乎乎、活泼调皮，偶尔爱撒娇"
        st.rerun()

    st.session_state.model = st.selectbox("模型", list(MODELS.keys()), index=0)
    st.session_state.temperature = st.slider("创意度 (temperature)", 0.0, 1.5, 0.8, 0.1)
    st.session_state.max_tokens = st.slider("回复长度上限", 200, 4000, 1000, 100)
    st.session_state.with_history = st.checkbox("携带历史上下文", value=True)
    st.session_state.theme = st.selectbox("主题配色", list(THEMES.keys()), index=0)


# 应用主题
theme = THEMES[st.session_state.theme]
dark_css = ""
if st.session_state.theme == "暗夜黑":
    dark_css = """
        [data-testid="stChatMessage"] { background: #2a2b33; border-color: #3a3b44; }
        [data-testid="stChatMessageContent"] { color: #eee; }
        [data-testid="stChatMessage"]:has(div[aria-label="💗"]) [data-testid="stChatMessageContent"] {
            background: #4a3b55; color: #fff;
        }
        h1, h3, .msg-time { color: #f5b8cf; }
        .stTextInput input, .stSelectbox div, .stSlider { color: #eee; }
    """
st.markdown(
    f"""
    <style>
        .stApp {{ background: {theme['bg']}; }}
        [data-testid="stSidebar"] {{ background: {theme['side']}; }}
        {dark_css}
    </style>
    """,
    unsafe_allow_html=True
)

st.logo("resources/logo.png")
st.markdown('<div class="lace"></div>', unsafe_allow_html=True)
st.title("🧃 AI小米莱")
st.markdown('<div class="lace"></div>', unsafe_allow_html=True)


# 7. 当前会话
cur = current_chat()
if cur is None:
    new_chat()
    cur = current_chat()

messages = cur["messages"]

# 推荐问题（空对话时展示）
SUGGESTIONS = ["介绍一下你自己", "帮我写一段Python入门代码", "给我讲个冷笑话", "计划一下周末学习安排"]
if not messages:
    st.markdown("### 👋 我是小米莱🐰")
    st.info("有啥事想和我说呀～")
    st.markdown('<div class="suggestion">', unsafe_allow_html=True)
    cols = st.columns(2)
    for i, s in enumerate(SUGGESTIONS):
        if cols[i % 2].button(s, key=f"sug_{i}"):
            st.session_state["suggestion"] = s
    st.markdown("</div>", unsafe_allow_html=True)


def set_regen(i):
    st.session_state["regen"] = i


def copy_text(t):
    st.session_state["copy_text"] = t
    st.toast("已复制内容（可在下方文本框查看）", icon="📋")


def ai_avatar():
    """AI 头像：Streamlit 的 avatar 只接受 emoji 或图片路径，不能用汉字，这里统一用兔子 emoji。"""
    return "🐰"


# 8. 渲染历史（带时间、复制、删除、重生成）
for idx, m in enumerate(messages):
    avatar = "💗" if m["role"] == "user" else ai_avatar()
    with st.chat_message(m["role"], avatar=avatar):
        st.write(m["content"])
        if m.get("time"):
            st.markdown(f'<div class="msg-time">{m["time"]}</div>', unsafe_allow_html=True)

        # 每条消息的操作按钮
        c1, c2, c3 = st.columns([1, 1, 4])
        c1.button("📋 复制", key=f"copy_{idx}", on_click=copy_text, args=(m["content"],))
        if m["role"] == "assistant":
            c2.button("🔄 重生成", key=f"regen_{idx}", on_click=set_regen, args=(idx,))
        c3.empty()

    # 删除单条消息
    if st.button("🗑️ 删除这条", key=f"del_{idx}"):
        messages.pop(idx)
        save_chats()
        st.rerun()

# 最近一次复制的内容，放在可复制文本框里
if "copy_text" in st.session_state:
    st.text_area("📋 已复制的内容", value=st.session_state["copy_text"], height=120)


# 9. 调用模型的函数
def chat_stream(history_messages):
    """发起流式请求，返回生成器。"""
    stream = client.chat.completions.create(
        model=MODELS[st.session_state.model],
        messages=history_messages,
        stream=True,
        temperature=st.session_state.temperature,
        max_tokens=st.session_state.max_tokens,
    )

    def gen():
        for chunk in stream:
            if st.session_state.stop:
                break
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    return gen


def request_answer(base_messages):
    """流式获取一次回复，返回完整文本。"""
    st.session_state.stop = False
    with st.chat_message("assistant", avatar=ai_avatar()):
        with st.spinner("我思考一下…"):
            try:
                answer = st.write_stream(chat_stream(base_messages))
            except Exception as e:
                st.error(f"出错了：{e}")
                answer = ""
    return answer


# 10. 处理输入：普通提问 / 推荐问题 / 重生成
prompt = st.chat_input("在这里问我")
if "suggestion" in st.session_state:
    prompt = st.session_state.pop("suggestion")

# 重生成：删掉指定的旧 AI 回复，用其之前的上下文重新请求
if "regen" in st.session_state:
    regen_idx = st.session_state.pop("regen")
    # 截掉要重生成的那条（及其后若有附属消息，这里只重生成该条）
    base = messages[:regen_idx]
    for _ in range(len(messages) - regen_idx):
        messages.pop()
    answer = request_answer(build_messages({"messages": base}, st.session_state.with_history))
    if answer:
        messages.append({"role": "assistant", "content": answer, "time": now_str()})
        save_chats()
    st.rerun()

if prompt:
    messages.append({"role": "user", "content": prompt, "time": now_str()})
    if cur["title"] == "新对话":
        cur["title"] = prompt[:12]
    save_chats()

    with st.chat_message("user", avatar="💗"):
        st.write(prompt)

    answer = request_answer(build_messages(cur, st.session_state.with_history))
    if answer:
        messages.append({"role": "assistant", "content": answer, "time": now_str()})
        save_chats()

# 停止生成按钮（侧边栏外固定一个入口）
if st.session_state.get("stop") is False:
    pass
