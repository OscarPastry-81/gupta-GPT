import random
import streamlit as st
from google import genai
import helpers as h
import tabs

st.set_page_config(page_title="Gupta Genie", page_icon="🪔", layout="centered")
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "unlocked" not in st.session_state:
    st.session_state.unlocked = {"🏠 General"}

users = h.load_json(h.USERS_F, {})
chats = h.load_json(h.CHATS_F, {k: [] for k in h.PROFILES})
favs = h.load_json(h.FAVS_F, {k: [] for k in h.PROFILES})
shop = h.load_json(h.SHOP_F, [])
plan = h.load_json(h.PLAN_F, {d: "Not planned yet" for d in h.DAYS})
board = h.load_json(h.BOARD_F, [])
prefs = h.load_json(h.PREFS_F, {k: {"theme": "🪔 Warm Saffron & Gold", "avatar": None} for k in h.PROFILES})

for k in h.PROFILES:
    chats.setdefault(k, [])
    favs.setdefault(k, [])
    prefs.setdefault(k, {"theme": "🪔 Warm Saffron & Gold", "avatar": None})

DEFAULT_BADGES = {"🏠 General": "🏠", "👩 Niti": "👩‍🍳", "👨 Udit": "👨‍💼", "🧑 Naitiek": "🧑‍💻", "👦 Ivaan": "👦"}

with st.sidebar:
    st.header("👤 Family Profile")
    prof = st.selectbox("Choose Profile:", h.PROFILES)
    name = prof.split()[1]

    h.apply_custom_theme(prefs[prof]["theme"])

    if prefs[prof].get("avatar"):
        st.image(h.decode_avatar(prefs[prof]["avatar"]), width=120, caption=f"{name}'s Photo")

    rec = users.get(prof)
    has_pw = bool(rec and rec.get("password"))
    unlocked = prof == "🏠 General" or (rec and not has_pw) or (prof in st.session_state.unlocked)

    if prof != "🏠 General" and unlocked:
        if has_pw:
            if st.button("🔒 Lock Profile"):
                st.session_state.unlocked.discard(prof)
                st.rerun()
        else:
            if st.button("🔐 Set Optional Password"):
                users.pop(prof, None)
                h.save_json(h.USERS_F, users)
                st.session_state.unlocked.discard(prof)
                st.rerun()

if not unlocked:
    st.title(f"{DEFAULT_BADGES[prof]} {name}'s Profile")
    if prof not in users:
        if st.button("⏩ Continue Without Password", use_container_width=True):
            users[prof] = {"password": ""}
            h.save_json(h.USERS_F, users)
            st.session_state.unlocked.add(prof)
            st.rerun()
        st.divider()
        pw = st.text_input("Create Optional Password:", type="password")
        pw2 = st.text_input("Confirm Password:", type="password")
        if st.button("✅ Save Password"):
            if len(pw) >= 4 and pw == pw2:
                users[prof] = {"password": h.hash_pw(pw)}
                h.save_json(h.USERS_F, users)
                st.session_state.unlocked.add(prof)
                st.rerun()
            else:
                st.error("Password must be 4+ chars and match.")
    else:
        pw = st.text_input("Enter Password:", type="password")
        if st.button("🔓 Unlock"):
            if h.hash_pw(pw) == rec["password"]:
                st.session_state.unlocked.add(prof)
                st.rerun()
            else:
                st.error("Wrong password!")
        with st.expander("Forgot password?"):
            if st.button("📲 Send 6-Digit Code to Other Accounts"):
                users[prof]["reset_code"] = str(random.randint(100000, 999999))
                h.save_json(h.USERS_F, users)
                st.success("Code sent to other unlocked profiles!")
            if rec.get("reset_code"):
                ec = st.text_input("Enter 6-digit code:")
                npw = st.text_input("New password (blank to remove):", type="password")
                if st.button("✅ Verify & Reset"):
                    if ec.strip() == rec["reset_code"]:
                        users[prof] = {"password": h.hash_pw(npw) if len(npw) >= 4 else ""}
                        h.save_json(h.USERS_F, users)
                        st.session_state.unlocked.add(prof)
                        st.rerun()
                    else:
                        st.error("Incorrect code.")
    st.stop()

for op, od in users.items():
    if op != prof and od.get("reset_code"):
        st.warning(f"🔔 **Reset Alert:** **{op.split()[1]}** forgot their password! Code: **`{od['reset_code']}`**")

with st.sidebar:
    with st.expander("🎨 Customize Theme & Profile Pic", expanded=True):
        themes_list = ["🪔 Warm Saffron & Gold", "🌊 Sydney Harbour Blue", "🌿 Emerald Forest", "🍇 Royal Purple"]
        theme_choice = st.selectbox("Color Theme:", themes_list, index=themes_list.index(prefs[prof]["theme"]))
        if theme_choice != prefs[prof]["theme"]:
            prefs[prof]["theme"] = theme_choice
            h.save_json(h.PREFS_F, prefs)
            st.rerun()

        av_file = st.file_uploader("Upload Your Profile Picture:", type=["png", "jpg", "jpeg", "webp"], key=f"av_{prof}")
        if av_file and st.button("💾 Save Profile Picture", use_container_width=True):
            prefs[prof]["avatar"] = h.encode_avatar(av_file)
            h.save_json(h.PREFS_F, prefs)
            st.rerun()

        if prefs[prof].get("avatar") and st.button("🗑️ Remove Profile Picture"):
            prefs[prof]["avatar"] = None
            h.save_json(h.PREFS_F, prefs)
            st.rerun()

    st.divider()
    mode = st.selectbox("Mode:", ["🍛 Desi-Aussie Veg Chef", "✈️ Veg Trip Planner", "💪 High-Protein Veg Coach", "💡 General Assistant"])
    diet = st.radio("Diet:", ["Pure Veg (No Egg)", "Veg + Egg"])
    url_in = st.text_input("🔗 Paste URL (optional):")
    img_in = st.file_uploader("📸 Upload photo to ask AI:", type=["png", "jpg", "jpeg", "webp"])
    if st.button(f"🗑️ Clear {name}'s Chat"):
        chats[prof] = []
        h.save_json(h.CHATS_F, chats)
        st.rerun()

col_pic, col_title = st.columns([1, 5])
with col_pic:
    if prefs[prof].get("avatar"):
        st.image(h.decode_avatar(prefs[prof]["avatar"]), width=85)
    else:
        st.markdown(f"<div style='font-size: 56px; text-align: center;'>{DEFAULT_BADGES[prof]}</div>", unsafe_allow_html=True)
with col_title:
    st.title(f"🪔 {name}'s Gupta Genie")

tabs.render_all_tabs(client, prof, name, mode, diet, url_in, img_in, chats, favs, shop, plan, board)
