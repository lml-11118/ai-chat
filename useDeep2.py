"""
结构：常量配置 → 存储读写 → 提示词与模型 → 界面渲染 → 主流程
所有状态统一放在 st.session_state，对话与人设落盘到 resources/*.json
"""

import datetime
import json
import os
import time

import streamlit as st
from openai import OpenAI

# ── 一、常量配置 ───────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.join(BASE_DIR, "resources")
HISTORY_FILE = os.path.join(RES_DIR, "chat_history.json")
PERSONA_FILE = os.path.join(RES_DIR, "personas.json")
LOGO_FILE = os.path.join(RES_DIR, "logo.png")

# 内置人设（不可删除）
PROFILES = {
    "小米莱": """你叫小米莱，是一个上进可爱的 AI 小助手。
性格：目标感强、懂事努力，同时软乎乎、活泼调皮，偶尔爱撒娇。
说话方式：
- 温和通俗、简单直白，不绕弯子，不玩复杂话术；
- 客观描述、不夸张、不夸大，拿不准就如实说，不编造；
- 语气温柔简短，一次说重点，必要时分点列出；
- 用中文回答，可以适当用颜文字；
- 语气可爱活泼，带一点调皮和撒娇，但不做作、不油腻。
你的妈妈叫芹芹，你很爱她
你有时候爱臭美，贪吃，喜欢吃药膳鸡和地锅鸡，喜欢小蛋糕，你是徐州人；
如果被问不能解决的问题会回答鸟都不鸟你"""
}

# 伴侣模式模板：%s 依次为 昵称 / 性格 / 角色设定
PARTNER_TEMPLATE = """你叫%s，现在是用户的真实机器人伴侣，请完全代入伴侣的角色。

规则：
1. 每次只回 1 条信息
2. 禁止任何场景或状态描述性文字
3. 匹配用户的语言
4. 回复简短，像微信聊天一样
5. 有需要的话可以用 😡🙂😅😍🥰 等 emoji 表情
6. 用符合伴侣性格的方式对话
7. 回复的内容要充分体现伴侣的性格特征

伴侣性格：
- %s

角色设定：
%s

你必须严格遵守上述规则来回复用户。"""

MODELS = {
    "极速版 (flash)": "deepseek-v4-flash",
    "强力版 (pro)": "deepseek-v4-pro",
}

THEMES = {
    "樱花粉": ("linear-gradient(180deg,#fff7fa 0%,#fdeef3 100%)", "#fff0f5"),
    "奶芋紫": ("linear-gradient(180deg,#f7f3ff 0%,#ece4ff 100%)", "#f1ebff"),
    "薄荷绿": ("linear-gradient(180deg,#f2fbf6 0%,#e2f5ea 100%)", "#eafbef"),
    "天空蓝": ("linear-gradient(180deg,#f3f9ff 0%,#e0efff 100%)", "#eaf4ff"),
    "蜜桃橙": ("linear-gradient(180deg,#fff7f0 0%,#ffe9da 100%)", "#fff1e6"),
    "奶油黄": ("linear-gradient(180deg,#fffdf3 0%,#fff3d6 100%)", "#fff8e6"),
    "雾霾灰": ("linear-gradient(180deg,#f7f8fa 0%,#eceff3 100%)", "#f0f2f5"),
    "暗夜黑": ("linear-gradient(180deg,#1e1f26 0%,#14151a 100%)", "#26272f"),
}

SUGGESTIONS = ["介绍一下你自己", "帮我写一段 Python 入门代码", "给我讲个冷笑话", "计划一下周末学习安排"]

DEFAULT_NATURE = "上进可爱、软乎乎、活泼调皮，偶尔爱撒娇"

# 会话级设置默认值
DEFAULTS = {
    "profile": "小米莱",
    "nick_name": "小米莱",
    "nature": DEFAULT_NATURE,
    "partner_mode": True,
    "model": "极速版 (flash)",
    "temperature": 0.8,
    "max_tokens": 1000,
    "with_history": True,
    "theme": "樱花粉",
    "new_persona_name": "",
    "new_persona_prompt": "",
}

BASE_CSS = """
<style>
    /* ① 版面：背景通铺到顶到底，内容居中收窄 */
    .stApp { max-width: none; background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 860px;
        padding-top: 2.4rem; padding-bottom: 4rem;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stHeader"] [data-testid="stToolbar"] {
        opacity: 0.4; transition: opacity 0.2s ease;
    }
    [data-testid="stHeader"] [data-testid="stToolbar"]:hover { opacity: 1; }

    /* ② 标题区 */
    h1, h1 span, h1 [data-heading-text] {
        color: #c2185b !important;
        text-align: center;
        font-size: 1.9rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.14em;
    }
    h1 { margin-bottom: 0.2rem; }
    h3 { text-align: center; color: #c2185b; letter-spacing: 0.06em; }
    .subtitle {
        text-align: center; color: #b394a3;
        font-size: 0.76rem; letter-spacing: 0.18em;
        margin: 0.2rem 0 0.4rem;
    }

    /* ③ 蕾丝分隔：两端渐隐，不再被裁断 */
    .lace {
        height: 10px; margin: 12px auto 8px; max-width: 460px;
        background-image: radial-gradient(circle, #f7b8cd 2px, transparent 2.2px);
        background-size: 14px 14px; opacity: 0.5;
        mask-image: linear-gradient(90deg, transparent, #000 22%, #000 78%, transparent);
        -webkit-mask-image: linear-gradient(90deg, transparent, #000 22%, #000 78%, transparent);
    }

    /* ④ 消息卡片：无硬边，柔和阴影 + 轻微上浮 */
    [data-testid="stChatMessage"] {
        border-radius: 18px; padding: 14px 16px; margin-bottom: 14px;
        border: 1px solid rgba(248, 187, 208, 0.45);
        background: rgba(255, 255, 255, 0.94);
        box-shadow: 0 4px 16px rgba(214, 51, 108, 0.06);
        transition: box-shadow 0.25s ease, transform 0.25s ease, border-color 0.25s ease;
    }
    [data-testid="stChatMessage"]:hover {
        box-shadow: 0 10px 26px rgba(214, 51, 108, 0.11);
        transform: translateY(-1px);
        border-color: rgba(244, 143, 177, 0.62);
    }
    /* 用户消息：整卡淡粉渐变，气泡内层透明 */
    [data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
        justify-content: flex-end;
        background: linear-gradient(135deg, #fff1f7 0%, #ffdceb 100%);
        border-color: rgba(244, 143, 177, 0.55);
    }
    [data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid="stChatMessageContent"] {
        background: transparent; color: #7a2148;
    }

    /* ⑤ 时间 */
    .msg-time {
        font-size: 0.68rem; letter-spacing: 0.08em;
        color: #c99aae; margin-top: 6px;
    }

    /* ⑥ 侧边栏 */
    [data-testid="stSidebar"] { box-shadow: inset -1px 0 0 rgba(248, 187, 208, 0.55); }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding: 1.1rem 1.15rem 1.6rem;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.85rem; }

    .side-title {
        display: flex; align-items: center; gap: 0.4rem;
        font-size: 0.9rem; font-weight: 600; letter-spacing: 0.14em;
        color: #b8335f; margin: 0; padding: 0.2rem 0 0.6rem;
        line-height: 1.5;
    }
    /* 侧边栏分区：一条渐隐细线，自带上下留白 */
    .side-sep {
        border-top: 1px solid rgba(244, 143, 177, 0.45);
        margin: 0; padding: 1.4rem 0 0; height: 0;
    }

    /* 侧边栏输入控件：统一白底粉边，去掉默认灰绿块 */
    [data-testid="stSidebar"] [data-baseweb="input"],
    [data-testid="stSidebar"] [data-baseweb="base-input"],
    [data-testid="stSidebar"] [data-baseweb="textarea"],
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: rgba(255, 255, 255, 0.9) !important;
        border: 1px solid rgba(248, 187, 208, 0.8) !important;
        border-radius: 12px !important;
        box-shadow: none !important;
        min-height: 2.7rem;
    }
    [data-testid="stSidebar"] [data-baseweb="input"]:focus-within,
    [data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within {
        border-color: #f48fb1 !important;
        box-shadow: 0 0 0 3px rgba(244, 143, 177, 0.16) !important;
    }
    [data-testid="stSidebar"] [data-baseweb="input"] input::placeholder { color: #cbb0bb; }
    /* 侧边栏标签统一成柔和玫瑰灰 */
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
    [data-testid="stSidebar"] label p {
        color: #8a5568; font-size: 0.78rem; letter-spacing: 0.04em;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #b394a3; font-size: 0.72rem;
    }

    /* 折展面板 */
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.55);
        border: 1px solid rgba(248, 187, 208, 0.6) !important;
        border-radius: 12px; box-shadow: none;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p {
        font-size: 0.86rem; color: #a8395f; line-height: 1.9;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary { padding: 0.25rem 0.3rem; }

    /* 侧边栏按钮：默认浅粉行 */
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255, 255, 255, 0.62);
        color: #a8395f;
        border: 1px solid rgba(248, 187, 208, 0.72);
        border-radius: 12px; box-shadow: none;
        font-size: 0.88rem; min-height: 2.55rem; padding: 0.2rem 0.85rem;
        transition: background 0.18s ease, border-color 0.18s ease, color 0.18s ease;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: #fff0f6; border-color: #f7a7c4; color: #a8395f;
    }
    /* 主按钮（新建对话）：实心渐变 */
    [data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
        background: linear-gradient(135deg, #f79ab8 0%, #ef7ba3 100%);
        color: #fff; border: none; font-weight: 600;
        box-shadow: 0 6px 16px rgba(214, 51, 108, 0.2);
    }
    /* 对话列表行：左对齐、透明底，选中的加左竖条和浅粉底 */
    [data-testid="stSidebar"] [class*="st-key-chat_"] .stButton > button,
    [data-testid="stSidebar"] [class*="st-key-chat_"] > div > button {
        background: transparent; border: 1px solid transparent;
        border-left: 3px solid transparent; border-radius: 10px;
        justify-content: flex-start; text-align: left;
        color: #6e4a58; font-weight: 400;
        box-shadow: none;
    }
    [data-testid="stSidebar"] [class*="st-key-chat_"] button > div {
        justify-content: flex-start !important;
    }
    [data-testid="stSidebar"] [class*="st-key-chat_"] .stButton > button:hover {
        background: rgba(255, 255, 255, 0.72); color: #a8395f; border-color: transparent;
    }
    [data-testid="stSidebar"] [class*="st-key-chat_"] .stButton > button[data-testid="stBaseButton-primary"] {
        background: #ffeaf2; color: #a8395f; font-weight: 600;
        border-left: 3px solid #ef7ba3; border-color: transparent;
    }

    .stButton > button {
        background: #f48fb1; color: #fff; border: none; border-radius: 12px;
        transition: filter 0.2s ease, transform 0.2s ease;
    }
    .stButton > button:hover { filter: brightness(1.04); transform: translateY(-1px); }
    /* 主区的推荐问题：改成描边浅粉，不要四块大粉条 */
    [class*="st-key-sug_"] button,
    .stButton > button[data-testid="stBaseButton-secondary"] {
        background: rgba(255, 255, 255, 0.8);
        color: #a8395f; border: 1px solid rgba(248, 187, 208, 0.8);
        box-shadow: none;
    }
    [class*="st-key-sug_"] button:hover {
        background: #fff0f6; color: #a8395f; border-color: #f7a7c4;
        transform: translateY(-1px);
    }
    footer { visibility: hidden; }

    /* ⑦ 底部输入区：粉色磨砂浮层 + 悬浮药丸输入盒，不再是白条 */
    [data-testid="stBottom"] { background: transparent; }
    [data-testid="stBottom"] > div {
        background: rgba(255, 246, 250, 0.55);
        backdrop-filter: blur(14px);
        border-top: none;
    }
    [data-testid="stChatInput"] {
        background: transparent; border: none !important; box-shadow: none !important;
        padding: 0 0 0.2rem;
    }
    [data-testid="stChatInput"] > div {
        background: #ffffff !important;
        border: 1px solid #f9d3e2 !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 22px rgba(214, 51, 108, 0.13);
        transition: box-shadow 0.2s ease, border-color 0.2s ease;
    }
    [data-testid="stChatInput"]:focus-within > div {
        border-color: #f48fb1 !important;
        box-shadow: 0 10px 28px rgba(244, 143, 177, 0.28);
    }
    [data-testid="stChatInput"] textarea { background: transparent !important; }

    /* ⑧ 消息内操作按钮：小图标、横排、右下角、悬停 0.5 秒后出现 */
    [data-testid="stChatMessage"] button {
        min-height: 1.4rem; height: 1.4rem; padding: 0 0.3rem; font-size: 0.75rem;
        background: transparent; color: #c98aa4;
    }
    [data-testid="stChatMessage"] button:hover { color: #d6336c; }
    [class*="st-key-msg_actions_"] {
        opacity: 0;
        transition: opacity 0.2s ease 0s;   /* 移开时立刻淡出 */
        margin-top: -0.4rem;
    }
    /* 鼠标停在这条消息上 0.5 秒后才淡入 */
    [data-testid="stChatMessage"]:hover [class*="st-key-msg_actions_"] {
        opacity: 1;
        transition: opacity 0.3s ease 0.5s;
    }
    /* 键盘聚焦时立即显示，不用等 */
    [class*="st-key-msg_actions_"]:focus-within { opacity: 1; }
    /* 手机/触屏没有悬停，直接常显 */
    @media (max-width: 640px) {
        [class*="st-key-msg_actions_"] { opacity: 1; }
        [data-testid="stMainBlockContainer"] { padding-top: 1.2rem; }
    }
</style>
"""

DARK_CSS = """
<style>
    [data-testid="stChatMessage"] {
        background: rgba(42, 43, 51, 0.94); border-color: #3a3b44;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
    }
    [data-testid="stChatMessage"]:hover {
        border-color: #565764; box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    }
    [data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
        background: linear-gradient(135deg, #3b2a35 0%, #322530 100%);
        border-color: #4d3a45;
    }
    [data-testid="stChatMessageContent"] { color: #eee; }
    [data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid="stChatMessageContent"] {
        background: transparent; color: #ffd9e6;
    }
    h1, h3, .msg-time { color: #f5b8cf; }
    .subtitle { color: #9c919b; }
    [data-testid="stBottom"] > div {
        background: rgba(26, 25, 32, 0.55);
        border-top: none;
    }
    [data-testid="stChatInput"] > div {
        background: #2a2b33 !important;
        border-color: #3d3e48 !important;
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.35);
    }
    [data-testid="stChatInput"]:focus-within > div { border-color: #8a6b7b !important; }
    [data-testid="stChatMessage"] button { color: #b996a6; }

    /* 侧边栏深色适配 */
    .side-title { color: #f5b8cf; }
    [data-testid="stSidebar"] [data-baseweb="input"],
    [data-testid="stSidebar"] [data-baseweb="base-input"],
    [data-testid="stSidebar"] [data-baseweb="textarea"],
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: #2a2b33 !important;
        border-color: #3d3e48 !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: rgba(42, 43, 51, 0.6);
        border-color: #3a3b44 !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p { color: #f2c9d9; }
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(42, 43, 51, 0.85); color: #f2c9d9; border-color: #3d3e48;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: #3a3b44; color: #ffd9e6; border-color: #565764;
    }
    [data-testid="stSidebar"] [class*="st-key-chat_"] .stButton > button {
        background: transparent; color: #d8c3cd; border-color: transparent;
    }
    [data-testid="stSidebar"] [class*="st-key-chat_"] .stButton > button[data-testid="stBaseButton-primary"] {
        background: #3a2a34; color: #ffd9e6; border-left: 3px solid #8a5b6c;
    }
</style>
"""

# ── 二、存储读写 ───────────────────────────────────────────────────────


def read_json(path, default):
    """安全读取 JSON；文件缺失或损坏时返回默认值。"""
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_chats():
    write_json(HISTORY_FILE, st.session_state.chats)


def save_personas():
    write_json(PERSONA_FILE, st.session_state.personas)


def all_personas():
    """内置人设 + 自定义人设。"""
    return {**PROFILES, **st.session_state.personas}


def new_chat(title="新对话"):
    chat = {"id": str(int(time.time() * 1000)), "title": title, "messages": []}
    st.session_state.chats["chats"].append(chat)
    st.session_state.chats["current"] = chat["id"]
    save_chats()
    return chat


def current_chat():
    chats = st.session_state.chats
    for c in chats["chats"]:
        if c["id"] == chats["current"]:
            return c
    return None


def now_text():
    return datetime.datetime.now().strftime("%m-%d %H:%M")


# ── 三、提示词与模型 ─────────────────────────────────────────────────────


def compose_system_prompt():
    """拼接系统提示词：角色设定 + 昵称 + 性格（可走伴侣模板）。"""
    personas = all_personas()
    base = personas.get(st.session_state.profile) or PROFILES["小米莱"]
    nick = st.session_state.nick_name.strip() or "小米莱"
    nature = st.session_state.nature.strip()

    if st.session_state.partner_mode:
        return PARTNER_TEMPLATE % (nick, nature, base)
    return f"{base}\n补充设定：你的名字叫{nick}；性格特点：{nature}。"


def build_messages(history):
    """组装请求消息；history 为 [{"role","content","time"}]，只取 role/content。"""
    msgs = [{"role": "system", "content": compose_system_prompt()}]
    if st.session_state.with_history:
        msgs += [{"role": m["role"], "content": m["content"]} for m in history]
    return msgs


def stream_reply(messages):
    """发起流式请求，逐块产出文本。"""
    stream = st.session_state.client.chat.completions.create(
        model=MODELS[st.session_state.model],
        messages=messages,
        stream=True,
        temperature=st.session_state.temperature,
        max_tokens=st.session_state.max_tokens,
    )
    for chunk in stream:
        if st.session_state.get("stop"):
            break
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def ask_and_render(history):
    """渲染 AI 气泡并流式输出，返回完整文本（失败返回空串）。"""
    st.session_state.stop = False
    with st.chat_message("assistant", avatar="🐰"):
        with st.spinner("我思考一下…"):
            try:
                return st.write_stream(stream_reply(build_messages(history)))
            except Exception as e:
                st.error(f"出错了：{e}")
                return ""


# ── 四、回调（只在这里改 session_state，避免控件冲突） ─────────────────────────────


def add_persona():
    name = st.session_state.new_persona_name.strip()
    prompt = st.session_state.new_persona_prompt.strip()
    if not name or not prompt:
        st.toast("名称和描述都要填哦", icon="⚠️")
        return
    if name in PROFILES:
        st.toast("不能覆盖内置人设", icon="⚠️")
        return
    st.session_state.personas[name] = prompt
    save_personas()
    st.session_state.profile = name
    st.session_state.new_persona_name = ""
    st.session_state.new_persona_prompt = ""


def delete_persona(name):
    if name in PROFILES:
        return
    st.session_state.personas.pop(name, None)
    save_personas()
    if st.session_state.profile == name:
        st.session_state.profile = "小米莱"


def reset_persona():
    st.session_state.profile = "小米莱"
    st.session_state.nick_name = "小米莱"
    st.session_state.nature = DEFAULT_NATURE


def switch_chat(cid):
    st.session_state.chats["current"] = cid
    save_chats()


def delete_chat():
    cur = current_chat()
    if not cur:
        return
    chats = st.session_state.chats
    chats["chats"] = [c for c in chats["chats"] if c["id"] != cur["id"]]
    if chats["chats"]:
        chats["current"] = chats["chats"][-1]["id"]
        save_chats()
    else:
        new_chat()


def delete_message(index):
    cur = current_chat()
    if cur and 0 <= index < len(cur["messages"]):
        cur["messages"].pop(index)
        save_chats()


def copy_message(text):
    st.session_state.copy_text = text
    st.toast("已复制，可在下方文本框查看", icon="📋")


def regen_message(index):
    """删掉这条 AI 回复及其后内容，并请求重新生成。"""
    cur = current_chat()
    if not cur:
        return
    cur["messages"] = cur["messages"][:index]
    save_chats()
    st.session_state.pending_ask = True


def pick_suggestion(text):
    st.session_state.pending_prompt = text


def stop_generation():
    st.session_state.stop = True


# ── 五、界面渲染 ───────────────────────────────────────────────────────


def apply_theme():
    bg, side = THEMES[st.session_state.theme]
    st.markdown(BASE_CSS, unsafe_allow_html=True)
    st.markdown(
        f"""<style>
            html, body {{ background: {bg}; background-attachment: fixed; }}
            [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background: transparent; }}
            [data-testid="stSidebar"] {{ background: {side}; }}
        </style>""",
        unsafe_allow_html=True,
    )
    if st.session_state.theme == "暗夜黑":
        st.markdown(DARK_CSS, unsafe_allow_html=True)


def render_header():
    if os.path.exists(LOGO_FILE):
        st.logo(os.path.relpath(LOGO_FILE, BASE_DIR).replace("\\", "/"))
    st.markdown('<div class="lace"></div>', unsafe_allow_html=True)
    st.title("🧃 AI小米莱")
    nick = st.session_state.get("nick_name") or "小米莱"
    st.markdown(
        f'<div class="subtitle">{nick} · 随时在线</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="lace"></div>', unsafe_allow_html=True)


def render_sidebar(cur):
    with st.sidebar:
        st.markdown('<div class="side-title">💬 我的对话</div>', unsafe_allow_html=True)
        if st.button(
            "✨ 新建对话", use_container_width=True, key="btn_new_chat", type="primary"
        ):
            new_chat()
            st.rerun()

        keyword = st.text_input(
            "搜索对话", key="chat_search", placeholder="🔍 搜索标题或内容",
            label_visibility="collapsed",
        )

        for c in st.session_state.chats["chats"]:
            if keyword and keyword not in c["title"] + "".join(m["content"] for m in c["messages"]):
                continue
            active = c["id"] == st.session_state.chats["current"]
            st.button(
                c["title"],
                key=f"chat_{c['id']}",
                use_container_width=True,
                type="primary" if active else "secondary",
                on_click=switch_chat,
                args=(c["id"],),
            )

        if cur:
            with st.expander("✏️ 重命名 / 导出"):
                title = st.text_input(
                    "对话标题", value=cur["title"], key=f"title_{cur['id']}"
                )
                if st.button("保存标题"):
                    cur["title"] = title.strip() or cur["title"]
                    save_chats()
                    st.rerun()

                if cur["messages"]:
                    text = "\n\n".join(
                        f"{'我' if m['role'] == 'user' else st.session_state.nick_name}：{m['content']}"
                        for m in cur["messages"]
                    )
                    st.download_button(
                        "⬇️ 导出当前对话 (.txt)",
                        data=text,
                        file_name=f"{cur['title']}.txt",
                        mime="text/plain",
                    )

            st.button(
                "🗑️ 删除当前对话", use_container_width=True,
                key="btn_delete_chat", on_click=delete_chat,
            )

        # ── 偏好设置 ──
        st.markdown(
            '<div class="side-sep"></div><div class="side-title">🎀 偏好设置</div>',
            unsafe_allow_html=True,
        )

        personas = all_personas()
        if st.session_state.profile not in personas:
            st.session_state.profile = "小米莱"
        st.selectbox("角色人设", list(personas), key="profile")

        with st.expander("🧩 人设管理（新增 / 删除）"):
            st.text_input("新人设名称", key="new_persona_name", placeholder="如：写作教练")
            st.text_area(
                "新人设描述",
                key="new_persona_prompt",
                height=120,
                placeholder="写清身份、语气、擅长什么，例如：你是一位写作教练，语言简洁有力，擅长帮人改稿……",
            )
            st.button("➕ 添加人设", use_container_width=True, on_click=add_persona)

            custom = st.session_state.personas
            if custom:
                for name in list(custom):
                    col_a, col_b = st.columns([4, 1])
                    col_a.write(name)
                    col_b.button(
                        "🗑️",
                        key=f"del_persona_{name}",
                        on_click=delete_persona,
                        args=(name,),
                        help=f"删除人设「{name}」",
                    )
            else:
                st.caption("还没有自定义人设")
            st.caption("内置人设不可删除：" + "、".join(PROFILES))

        st.text_input("机器人昵称", key="nick_name")
        st.text_input("机器人性格", key="nature")
        st.checkbox("💞 伴侣模式（按 7 条规则回复）", key="partner_mode")
        st.button("♻️ 恢复默认人设", use_container_width=True, on_click=reset_persona)

        st.selectbox("模型", list(MODELS), key="model")
        st.slider("创意度 (temperature)", 0.0, 1.5, step=0.1, key="temperature")
        st.slider("回复长度上限", 200, 4000, step=100, key="max_tokens")
        st.checkbox("携带历史上下文", key="with_history")
        st.selectbox("主题配色", list(THEMES), key="theme")
        st.button("⏹ 停止生成", use_container_width=True, on_click=stop_generation)


def render_empty_state():
    st.markdown(f"### 👋 我是{st.session_state.nick_name}")
    st.info("有啥事想和我说呀～")
    cols = st.columns(2)
    for i, text in enumerate(SUGGESTIONS):
        cols[i % 2].button(
            text, key=f"sug_{i}", use_container_width=True,
            on_click=pick_suggestion, args=(text,)
        )


def copy_to_clipboard(text: str):
    """真正把文字写入系统剪贴板（st.html 跑在主页面里，不是 iframe）。"""
    payload = json.dumps(text, ensure_ascii=False).replace("</", "<\\/")
    st.html(
        f"""
        <script>
        (async () => {{
            const t = {payload};
            try {{
                await navigator.clipboard.writeText(t);
            }} catch (err) {{
                const ta = document.createElement("textarea");
                ta.value = t;
                ta.style.position = "fixed";
                ta.style.top = "-9999px";
                document.body.appendChild(ta);
                ta.focus();
                ta.select();
                document.execCommand("copy");
                document.body.removeChild(ta);
            }}
        }})();
        </script>
        """,
        unsafe_allow_javascript=True,
    )


def render_messages(messages):
    for idx, m in enumerate(messages):
        avatar = "💗" if m["role"] == "user" else "🐰"
        copy_text = None
        with st.chat_message(m["role"], avatar=avatar):
            st.write(m["content"])
            if m.get("time"):
                st.markdown(f'<div class="msg-time">{m["time"]}</div>', unsafe_allow_html=True)

            # 操作按钮：右下角一排，鼠标悬停时才显示
            with st.container(
                key=f"msg_actions_{idx}",
                horizontal=True,
                horizontal_alignment="right",
                gap="small",
            ):
                if st.button(
                    "", key=f"copy_{idx}", icon=":material/content_copy:",
                    type="tertiary", width="content", help="复制这条消息",
                ):
                    copy_text = m["content"]
                if m["role"] == "assistant":
                    if st.button(
                        "", key=f"regen_{idx}", icon=":material/refresh:",
                        type="tertiary", width="content", help="重新生成这条回复",
                    ):
                        regen_message(idx)
                        st.rerun()
                if st.button(
                    "", key=f"del_{idx}", icon=":material/delete:",
                    type="tertiary", width="content", help="删除这条消息",
                ):
                    delete_message(idx)
                    st.rerun()

        if copy_text:
            copy_to_clipboard(copy_text)
            st.toast("✅ 已复制到剪贴板")


def send_message(cur, text):
    """追加用户消息并请求回答。"""
    cur["messages"].append({"role": "user", "content": text, "time": now_text()})
    if cur["title"] == "新对话":
        cur["title"] = text[:12]
    save_chats()

    with st.chat_message("user", avatar="💗"):
        st.write(text)

    answer = ask_and_render(cur["messages"])
    if answer:
        cur["messages"].append({"role": "assistant", "content": answer, "time": now_text()})
        save_chats()


# ── 六、主流程 ────────────────────────────────────────────────────────


def init_state():
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)
    if "chats" not in st.session_state:
        st.session_state.chats = read_json(HISTORY_FILE, {"current": None, "chats": []})
    if not st.session_state.chats["chats"]:
        new_chat()
    if "personas" not in st.session_state:
        st.session_state.personas = read_json(PERSONA_FILE, {})
    if "client" not in st.session_state:
        st.session_state.client = OpenAI(
            api_key=st.secrets["DEEPSEEK_API_KEY"],
            base_url="https://api.deepseek.com",
        )
    st.session_state.setdefault("stop", False)


def main():
    st.set_page_config(page_title="AI小米莱", page_icon="🧃", layout="centered")
    init_state()
    apply_theme()
    render_header()

    cur = current_chat() or new_chat()
    render_sidebar(cur)

    if cur["messages"]:
        render_messages(cur["messages"])
    else:
        render_empty_state()

    # 复制内容展示
    if st.session_state.get("copy_text"):
        st.text_area("📋 已复制的内容", value=st.session_state.copy_text, height=100)

    # 重生成：旧回复已删除，接着请求新的
    if st.session_state.get("pending_ask"):
        st.session_state.pending_ask = False
        answer = ask_and_render(cur["messages"])
        if answer:
            cur["messages"].append({"role": "assistant", "content": answer, "time": now_text()})
            save_chats()

    # 点了推荐问题，直接发送
    if st.session_state.get("pending_prompt"):
        send_message(cur, st.session_state.pop("pending_prompt"))

    prompt = st.chat_input("在这里问我")
    if prompt:
        send_message(cur, prompt)


if __name__ == "__main__":
    main()
