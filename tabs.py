import streamlit as st
from PIL import Image
from google.genai import types
import helpers as h

def render_all_tabs(client, prof, name, mode, diet, url_in, img_in, chats, favs, shop, plan, board):
    t_chat, t_board, t_plan, t_fav, t_shop = st.tabs([
        "💬 Chat",
        f"📌 Board ({len(board)})",
        "📅 Meal Plan",
        f"⭐ Saved ({len(favs[prof])})",
        f"🛒 Shop ({len(shop)})",
    ])

    with t_chat:
        if prof == "👦 Ivaan":
            st.info("🛡️ **Kid-Safe Mode Active** for Ivaan.")

        msgs = chats[prof]
        quick_prompt = None

        if not msgs:
            st.caption("✨ **Tap a quick idea to get started:**")
            b1, b2, b3 = st.columns(3)
            if b1.button("🍛 Quick Veg Dinner", use_container_width=True):
                quick_prompt = "Suggest 3 easy, delicious Indian-Australian vegetarian dinner ideas I can make tonight in under 30 minutes."
            if b2.button("🥙 High-Protein Snack", use_container_width=True):
                quick_prompt = "Give me 3 tasty high-protein vegetarian snack ideas using ingredients from Coles, Woolies, or an Indian grocer."
            if b3.button("🚗 Sydney Day Trip", use_container_width=True):
                quick_prompt = "Plan a fun 1-day family trip from Sydney with great vegetarian food spots along the way."

        for i, m in enumerate(msgs):
            with st.chat_message(m["role"]):
                st.markdown(m["content"])
                if m["role"] == "assistant":
                    c1, c2 = st.columns(2)
                    if c1.button("⭐ Save to Favorites", key=f"f_{prof}_{i}"):
                        if m["content"] not in [x["content"] for x in favs[prof]]:
                            title_guess = m["content"].splitlines()[0][:40].replace("#", "").strip() or "Saved Note"
                            favs[prof].append({"title": title_guess, "content": m["content"]})
                            h.save_json(h.FAVS_F, favs)
                            st.toast("Saved to Favorites! ⭐")
                    if c2.button("🛒 Add to Shopping List", key=f"s_{prof}_{i}"):
                        with st.spinner("Extracting groceries..."):
                            ex = client.models.generate_content(
                                model="gemini-3.5-flash-lite",
                                contents=f"Extract ONLY grocery ingredients grouped by aisle (Produce, Dairy/Fridge, Pantry, Indian Grocer) as short bullets:\n\n{m['content']}"
                            )
                            for ln in ex.text.splitlines():
                                cl = ln.strip()
                                if cl and cl not in [x["item"] for x in shop]:
                                    shop.append({"item": cl, "done": False, "by": name})
                            h.save_json(h.SHOP_F, shop)
                            st.toast("Added to Family Shopping List! 🛒")

        photo = Image.open(img_in) if img_in else None
        if photo:
            st.image(photo, width=250)

        audio_val = st.audio_input("🎤 Speak your question (optional)", key=f"mic_{prof}_{len(msgs)}")
        typed_prompt = st.chat_input(f"Message {name}'s AI...")
        prompt = quick_prompt or typed_prompt

        if prompt or audio_val:
            if prompt and prof == "👦 Ivaan" and not h.is_kid_safe(prompt):
                st.error("🚫 **Blocked by Kid-Safe Filter:** That topic isn't allowed on Ivaan's profile.")
                st.stop()

            display_msg = prompt if prompt else "🎤 *(Voice Message)*"
            msgs.append({"role": "user", "content": display_msg})
            with st.chat_message("user"):
                st.markdown(display_msg)

            hist = [types.Content(role=("user" if x["role"] == "user" else "model"), parts=[types.Part.from_text(text=x["content"])]) for x in msgs[:-1]]
            ftext = (prompt or "Listen to this voice message and answer helpfully.") + (f"\n\n[Link {url_in}]:\n{h.read_website(url_in.strip())}" if url_in.strip() else "")
            parts = [types.Part.from_text(text=ftext)]
            if photo:
                parts.append(photo)
            if audio_val:
                parts.append(types.Part.from_bytes(data=audio_val.getvalue(), mime_type=audio_val.type or "audio/wav"))
            hist.append(types.Content(role="user", parts=parts))

            try:
                res = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=hist,
                    config=types.GenerateContentConfig(
                        system_instruction=h.get_system_prompt(prof, diet, mode),
                        safety_settings=h.get_safety_settings(prof),
                    ),
                )
                reply_text = res.text or "🛡️ That response was blocked by safety filters."
            except Exception:
                reply_text = "🛡️ Couldn't process that request—try asking another way!"

            msgs.append({"role": "assistant", "content": reply_text})
            chats[prof] = msgs
            h.save_json(h.CHATS_F, chats)
            st.rerun()

    with t_board:
        st.subheader("📌 Shared Family Noticeboard & Reminders")
        st.caption("Pin reminders, weekend plans, or notes for Niti, Udit, Naitiek, and Ivaan.")
        note_txt = st.text_input("✏️ Pin a new note:", placeholder="e.g. Saturday 10am: Cricket match | Buy paneer on Friday")
        if st.button("📌 Pin to Board") and note_txt.strip():
            board.insert(0, {"note": note_txt.strip(), "by": name})
            h.save_json(h.BOARD_F, board)
            st.rerun()
        if not board:
            st.info("No notes pinned yet—add one above for the whole family!")
        for bi, b in enumerate(board):
            col_n, col_del = st.columns([5, 1])
            col_n.success(f"**{b['by']}:** {b['note']}")
            if col_del.button("✖️", key=f"delb_{bi}"):
                board.pop(bi)
                h.save_json(h.BOARD_F, board)
                st.rerun()

    with t_plan:
        st.subheader("📅 Weekly Family Vegetarian Dinner Planner")
        saved_titles = ["Not planned yet"] + [f["title"] for f in favs[prof]]
        for day in h.DAYS:
            c_day, c_meal = st.columns([1, 3])
            c_day.markdown(f"**{day}**")
            updated = c_meal.text_input(f"Dinner {day}", value=plan.get(day, ""), label_visibility="collapsed", key=f"plan_{day}")
            if updated != plan.get(day, ""):
                plan[day] = updated
                h.save_json(h.PLAN_F, plan)
        if len(saved_titles) > 1:
            st.divider()
            q_day = st.selectbox("Assign to Day:", h.DAYS)
            q_fav = st.selectbox("Saved Recipe:", saved_titles[1:])
            if st.button("📌 Put on Meal Plan"):
                plan[q_day] = q_fav
                h.save_json(h.PLAN_F, plan)
                st.rerun()

    with t_fav:
        st.subheader(f"⭐ {name}'s Saved Favorites")
        if not favs[prof]:
            st.info("Click **⭐ Save to Favorites** under any AI reply in Chat.")
        for fi, fv in enumerate(favs[prof]):
            with st.expander(f"📌 {fv['title']}", expanded=(fi == 0)):
                st.markdown(fv["content"])
                if st.button("🗑️ Remove", key=f"df_{prof}_{fi}"):
                    favs[prof].pop(fi)
                    h.save_json(h.FAVS_F, favs)
                    st.rerun()

    with t_shop:
        st.subheader("🛒 Shared Family Shopping List")
        ni = st.text_input("➕ Add item:", placeholder="e.g. 500g Paneer, Coriander, Basmati Rice")
        if st.button("Add Item") and ni.strip():
            shop.append({"item": f"- {ni.strip()}", "done": False, "by": name})
            h.save_json(h.SHOP_F, shop)
            st.rerun()
        if not shop:
            st.info("Click **🛒 Add to Shopping List** under any recipe, or add items above.")
        else:
            for si, en in enumerate(shop):
                chk = st.checkbox(f"{en['item']} *(by {en['by']})*", value=en["done"], key=f"c_{si}")
                if chk != en["done"]:
                    shop[si]["done"] = chk
                    h.save_json(h.SHOP_F, shop)
            ca, cb = st.columns(2)
            if ca.button("✅ Clear Checked"):
                shop = [x for x in shop if not x["done"]]
                h.save_json(h.SHOP_F, shop)
                st.rerun()
            if cb.button("🗑️ Clear All"):
                shop = []
                h.save_json(h.SHOP_F, shop)
                st.rerun()
