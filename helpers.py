import urllib.request
import json
import os
import hashlib
import re
import base64
import streamlit as st
from google.genai import types

USERS_F = "family_users.json"
CHATS_F = "family_chats.json"
FAVS_F = "family_favs.json"
SHOP_F = "family_shop.json"
PLAN_F = "family_plan.json"
PREFS_F = "family_prefs.json"
BOARD_F = "family_board.json"

PROFILES = ["🏠 General", "👩 Niti", "👨 Udit", "🧑 Naitiek", "👦 Ivaan"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def encode_avatar(uploaded_file):
    return base64.b64encode(uploaded_file.getvalue()).decode("utf-8") if uploaded_file else None

def decode_avatar(b64_str):
    return base64.b64decode(b64_str) if b64_str else None

def read_website(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
        clean = re.sub(r"<[^>]+>", " ", html)
        return re.sub(r"\s+", " ", clean).strip()[:6000]
    except Exception as e:
        return f"(Could not load link: {e})"

def apply_custom_theme(theme_name):
    themes = {
        "🪔 Warm Saffron & Gold": ("#1E1B18", "#2B2620", "#FF9933", "#FFF8EE"),
        "🌊 Sydney Harbour Blue": ("#0F172A", "#1E293B", "#38BDF8", "#F8FAFC"),
        "🌿 Emerald Forest": ("#062016", "#0D3324", "#34D399", "#ECFDF5"),
        "🍇 Royal Purple": ("#1A1025", "#291A3A", "#C084FC", "#FAF5FF"),
    }
    bg, sec_bg, primary, text = themes.get(theme_name, themes["🪔 Warm Saffron & Gold"])
    st.markdown(
        f"""
        <style>
        .stApp {{ background-color: {bg}; color: {text}; }}
        [data-testid="stSidebar"] {{ background-color: {sec_bg}; }}
        .stButton>button {{ border-color: {primary}; color: {primary}; }}
        .stButton>button:hover {{ background-color: {primary}; color: {bg}; }}
        </style>
        """,
        unsafe_allow_html=True,
    )

def is_kid_safe(text):
    blocked = [
        r"\b(sex|sexual|porn|nsfw|nude|naked|hentai|xxx|erotic|boobs|dick|penis|vagina)\b",
        r"\b(fuck|shit|bitch|bastard|asshole|cunt|whore|slut|dickhead|motherfucker)\b",
        r"\b(suicide|self[- ]?harm|kill myself|murder|gore|torture|cocaine|heroin|meth|weed|vape|alcohol|drunk)\b",
        r"\b(gamble|gambling|betting|casino)\b",
    ]
    low = text.lower()
    return not any(re.search(p, low) for p in blocked)

def get_safety_settings(profile):
    level = types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE if profile == "👦 Ivaan" else types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    return [
        types.SafetySetting(category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT, threshold=level),
        types.SafetySetting(category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH, threshold=level),
        types.SafetySetting(category=types.HarmCategory.HARM_CATEGORY_HARASSMENT, threshold=level),
        types.SafetySetting(category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT, threshold=level),
    ]

def get_system_prompt(profile, diet, mode):
    contexts = {
        "🏠 General": "Helping the whole Gupta family (Niti, Udit, Naitiek, Ivaan) in Sydney, Australia.",
        "👩 Niti": "Talking directly to Niti (mum). Warm, organized, great with Indian-Australian veg cooking and family ideas.",
        "👨 Udit": "Talking directly to Udit (dad). Sharp, practical, great with business, finance, NSW road trips, and veg food.",
        "🧑 Naitiek": "Talking directly to Naitiek (app creator, Year 9 at Penrith Selective). Sharp, encouraging, great with coding, veg fitness, photography, commerce.",
        "👦 Ivaan": "Talking directly to Ivaan (younger brother). STRICT KID-SAFE MODE: Keep all responses 100% G-rated, age-appropriate, positive, and educational. Immediately refuse any adult, violent, explicit, swearing, or mature topics and redirect to school, sports, science, or veg snacks.",
    }
    return (
        f"{contexts[profile]} Current Mode: {mode}. "
        f"STRICT RULE: Every single food suggestion MUST be 100% vegetarian ({diet}). "
        "Never suggest meat, chicken, fish, or seafood. Use Australian units (g, mL, °C) "
        "and ingredients from Coles, Woolworths, or Sydney Indian grocers."
    )
