"""DocuMind member card and profile editor. Saved avatars keep their original URIs."""
from base64 import b64encode
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import unquote

import streamlit as st


AVATAR_PRESETS = {
    "Use Initials (Default)": "",
    "✨ Cosmic Rocket": "data:image/svg+xml;utf8,<svg viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'><defs><linearGradient id='gRocket' x1='0%25' y1='0%25' x2='100%25' y2='100%25'><stop offset='0%25' stop-color='%23EC4899'/><stop offset='100%25' stop-color='%23F43F5E'/></linearGradient></defs><circle cx='50' cy='50' r='50' fill='url(%23gRocket)'/><path d='M50 25c-3 8-5 15-5 25 0 15 5 25 5 25s5-10 5-25c0-10-2-17-5-25z' fill='white'/><path d='M40 55c-2 6-2 12 0 15 3 0 6-3 8-8zM60 55c2 6 2 12 0 15-3 0-6-3-8-8z' fill='white' opacity='0.7'/></svg>",
    "🧠 AI Intelligence": "data:image/svg+xml;utf8,<svg viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'><defs><linearGradient id='gBrain' x1='0%25' y1='0%25' x2='100%25' y2='100%25'><stop offset='0%25' stop-color='%238B5CF6'/><stop offset='100%25' stop-color='%236366F1'/></linearGradient></defs><circle cx='50' cy='50' r='50' fill='url(%23gBrain)'/><path d='M38 42c-4 0-7 3-7 7 0 2 1 4 2 5-1 1-2 2-2 4 0 3 2 6 5 6h1c0 3 3 5 6 5s6-2 6-5h1c3 0 5-3 5-6 0-2-1-3-2-4 1-1 2-3 2-5 0-4-3-7-7-7zm24 0c-4 0-7 3-7 7 0 2 1 3 2 4-1 1-2 2-2 5 0 3 2 6 5 6h1c0 3 3 5 6 5s6-2 6-5h1c3 0 5-3 5-6 0-2-1-3-2-4 1-1 2-2 2-4 0-4-3-7-7-7z' fill='white' opacity='0.9'/></svg>",
    "💻 Tech Developer": "data:image/svg+xml;utf8,<svg viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'><defs><linearGradient id='gDev' x1='0%25' y1='0%25' x2='100%25' y2='100%25'><stop offset='0%25' stop-color='%2306B6D4'/><stop offset='100%25' stop-color='%233B82F6'/></linearGradient></defs><circle cx='50' cy='50' r='50' fill='url(%23gDev)'/><path d='M35 40l-15 10 15 10M65 40l15 10-15 10M45 65l10-30' stroke='white' stroke-width='6' stroke-linecap='round' stroke-linejoin='round' fill='none'/></svg>",
    "⚡ Cyber Speed": "data:image/svg+xml;utf8,<svg viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'><defs><linearGradient id='gLightning' x1='0%25' y1='0%25' x2='100%25' y2='100%25'><stop offset='0%25' stop-color='%23FBBF24'/><stop offset='100%25' stop-color='%23F59E0B'/></linearGradient></defs><circle cx='50' cy='50' r='50' fill='url(%23gLightning)'/><path d='M55 25L35 50h15L45 75l20-25H50z' fill='white'/></svg>",
    "🎓 Academic Scholar": "data:image/svg+xml;utf8,<svg viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'><defs><linearGradient id='gGrad' x1='0%25' y1='0%25' x2='100%25' y2='100%25'><stop offset='0%25' stop-color='%2310B981'/><stop offset='100%25' stop-color='%23059669'/></linearGradient></defs><circle cx='50' cy='50' r='50' fill='url(%23gGrad)'/><path d='M50 28L25 40l25 12 25-12zM32 46v12c0 5 8 8 18 8s18-3 18-8V46M71 42v15' stroke='white' stroke-width='4' stroke-linecap='round' stroke-linejoin='round' fill='none'/></svg>"
}


def _svg(data):
    return "data:image/svg+xml;base64," + b64encode(data).decode("ascii")


_CAT = _svg(Path(__file__).with_name("profile-cat.svg").read_bytes())
# The existing presets contain URL-encoded SVG attributes. Keep the saved
# strings identical, using base64 only when displaying them on the page.
_THUMBNAILS = {
    uri: _svg(unquote(uri.split(",", 1)[1]).encode())
    for uri in AVATAR_PRESETS.values() if uri
}
_PRESET_CSS = "".join(
    f'.st-key-profile_preset_{i} {{ --portrait: url("{src}"); }}'
    for i, src in enumerate(_THUMBNAILS.values(), 1)
)
_ART = {
    "brand": '<path d="M3 8 17 13V33L3 27Z" fill="#b2a4ff"/><path d="M17 13 31 8V27L17 33Z" fill="#8972db"/><path d="M24 1Q25 7 31 8Q25 9 24 15Q23 9 17 8Q23 7 24 1Z" fill="#ff805f"/>',
    "person": '<rect x="2" y="6" width="32" height="24" rx="5" fill="#ff9c7e"/><circle cx="12" cy="15" r="4" fill="#fff8df"/><path d="M6 25q1-6 6-6t6 6Z" fill="#fff8df"/><path d="M22 15h7m-7 6h5"/>',
    "contact": '<rect x="3" y="7" width="30" height="23" rx="4" fill="#79d5bc"/><path d="m5 28 11-10m15 10-11-10"/><path d="M3 10q0-3 4-3h22q4 0 4 3L20 21q-2 2-4 0Z" fill="#ceffeb"/>',
    "notes": '<path d="M5 5h23v20l-7 7H5Z" fill="#ffdb76"/><path d="M21 32v-7h7M10 12h7m-7 5h4"/><path d="m17 20 12-16q2-2 5 2L22 23l-7 3Z" fill="#fffaf2"/><path d="m17 20 5 3M27 7l5 3" />',
    "camera": '<path d="M3 13q0-3 3-3h5l3-5h8l3 5h5q3 0 3 3v15q0 3-3 3H6q-3 0-3-3Z" fill="#b3a6ff"/><circle cx="18" cy="20" r="7" fill="#fffaf1"/><path d="m27 14h1"/>',
}
_ICONS = {
    key: _svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36" fill="none" stroke="#272341" stroke-linecap="round" stroke-linejoin="round" stroke-width="2">{art}</svg>'.encode())
    for key, art in _ART.items()
}


def _heading(icon, label):
    st.html(f'<h2 class="member-section"><img src="{_ICONS[icon]}" width="32" alt="">{label}</h2>')


def _member_card(name, role, joined, avatar):
    source = _THUMBNAILS.get(avatar, avatar)
    photo = (f'<img src="{escape(source, quote=True)}" alt="Your profile photo">'
             if source else escape(name[:1].upper() or "U"))
    return f"""
    <div class="member-card">
      <img class="member-cat" src="{_CAT}" width="240" alt="">
      <div class="member-portrait">{photo}</div>
      <div class="member-identity">
        <strong title="{escape(name)}" dir="auto">{escape(name) or "Your name"}</strong>
        <span>{escape(role)}</span>
      </div>
      <div class="member-date">Member since <b>{escape(joined)}</b></div>
    </div>"""


def _progress(draft):
    fields = (("name", "Display name"), ("phone", "Contact number"),
              ("bio", "Biography"), ("avatar", "Profile photo"))
    percent = sum(bool(draft[key]) for key, _ in fields) * 100 // len(fields)
    items = []
    for key, label in fields:
        status = "Added" if draft[key] else ("Required" if key == "name" else "Optional")
        items.append(f'<li class="member-{status.lower()}">{label}<small>{status}</small></li>')
    return f"""
    <section class="member-progress">
      <div class="member-ring" style="--done:{percent}%">{percent}%</div>
      <div><h2>Profile completion</h2><ul>{"".join(items)}</ul></div>
    </section>"""


def _set_avatar(uri):
    st.session_state.temp_avatar = uri
    st.session_state.pop("profile_upload_error", None)
    # Clear the uploader after use. A previous upload must never replace a
    # later preset or reinstate a removed photo on the next Streamlit rerun.
    st.session_state.profile_upload_id += 1


def _upload_photo(key, process_image):
    upload = st.session_state.get(key)
    if upload is not None:
        image = process_image(upload)
        if image:
            _set_avatar(image)
        else:
            st.session_state.profile_upload_id += 1
            st.session_state.profile_upload_error = "Couldn’t read this photo. Try a different PNG or JPG."


def _photo_controls(avatar, process_image):
    with st.container(key="member_photo_title", horizontal=True, vertical_alignment="center"):
        _heading("camera", "Profile photo")
        if avatar:
            st.button("Remove photo", key="remove_avatar_btn", type="tertiary",
                      on_click=_set_avatar, args=("",))
    with st.container(key="member_presets", horizontal=True):
        for i, (label, uri) in enumerate(AVATAR_PRESETS.items()):
            text = label.split(" ", 1)[1] if uri else "Use initials"
            chosen = avatar == uri
            st.button(text + (" (selected)" if chosen else ""), key=f"profile_preset_{i}",
                      type="primary" if chosen else "secondary", help=text,
                      on_click=_set_avatar, args=(uri,))
    key = f"profile_upload_{st.session_state.profile_upload_id}"
    st.file_uploader("Upload a photo", type=["png", "jpg", "jpeg"], key=key,
                     label_visibility="collapsed", on_change=_upload_photo,
                     args=(key, process_image))
    if st.session_state.get("profile_upload_error"):
        st.error(st.session_state.profile_upload_error)


def _edit_fields(profile, email):
    roles = ["Standard Account", "Student", "Lecturer", "Researcher", "Developer", "Guest"]
    genders = ["Prefer not to say", "Male", "Female", "Other"]
    if profile["role"] not in roles:
        roles.append(profile["role"])
    if profile["gender"] not in genders:
        genders.append(profile["gender"])

    _heading("person", "Personal details")
    name, role = st.columns(2)
    display_name = name.text_input("Display name", profile["name"], key="profile_display_name",
                                   placeholder="Enter your name", help="The name shown in your workspace.")
    selected_role = role.selectbox("Role / designation", roles, index=roles.index(profile["role"]),
                                   key="profile_role", help="Your role at your institution.")
    gender, birthday = st.columns(2)
    selected_gender = gender.selectbox("Gender", genders, index=genders.index(profile["gender"]),
                                        key="profile_gender")
    birth_date = birthday.text_input("Date of birth", profile["birth_date"], placeholder="YYYY-MM-DD",
                                     key="profile_birth_date", help="Use the format YYYY-MM-DD.")
    _heading("contact", "Contact details")
    account, number = st.columns(2)
    account.text_input("Email address", email, disabled=True, icon=":material/lock:",
                       help="Your sign-in email is read-only.")
    phone = number.text_input("Contact number", profile["phone"], placeholder="+6012-3456789",
                              key="profile_phone", help="Optional phone number.")
    _heading("notes", "About me")
    bio = st.text_area("Biography / notes", profile["bio"], key="profile_bio", height=100,
                       label_visibility="collapsed", placeholder="Write a short bio or add a note…")
    return dict(name=display_name.strip(), role=selected_role, gender=selected_gender,
                birth_date=birth_date.strip(), phone=phone.strip(), bio=bio.strip(),
                avatar=st.session_state.temp_avatar, joined_at=profile["joined_at"])


def _close_editor():
    for key in ("temp_avatar", "profile_upload_error", "profile_upload_id"):
        st.session_state.pop(key, None)
    st.session_state.edit_profile_active = False
    st.rerun()


def render_profile_editor(save_details, process_image):
    user = st.session_state.user
    saved = st.session_state.get("user_profile", {})
    profile = dict(name=saved.get("name") or user.get("name", ""),
                   phone=saved.get("phone", ""), role=saved.get("role", "Standard Account"),
                   bio=saved.get("bio", ""), gender=saved.get("gender", "Prefer not to say"),
                   birth_date=saved.get("birth_date", ""), avatar=saved.get("avatar", ""),
                   joined_at=saved.get("joined_at") or datetime.now().strftime("%B %d, %Y"))
    st.session_state.setdefault("temp_avatar", profile["avatar"])
    st.session_state.setdefault("profile_upload_id", 0)
    css = Path(__file__).with_name("profile_studio.css").read_text(encoding="utf-8")
    st.html(f"<style>{css}{_PRESET_CSS}</style>")
    st.html(f"""
      <header class="member-header">
        <strong><img src="{_ICONS['brand']}" width="34" alt="">DocuMind</strong>
        <h1>Edit profile</h1><span>Signed in</span>
      </header>""")

    with st.container(key="member_editor"):
        left, right = st.columns([0.39, 0.61])
        with left:
            with st.container(key="member_photo"):
                preview = st.empty()
                with st.container(key="member_controls"):
                    _photo_controls(st.session_state.temp_avatar, process_image)
            completion = st.empty()
        with right, st.container(key="member_form"):
            draft = _edit_fields(profile, user.get("email", ""))
            preview.html(_member_card(draft["name"], draft["role"], draft["joined_at"], draft["avatar"]))
            completion.html(_progress(draft))

            with st.container(key="member_actions", horizontal=True, horizontal_alignment="right",
                              vertical_alignment="center"):
                if draft != profile:
                    st.html('<span class="member-pending">Unsaved changes</span>')
                if st.button("Cancel", key="profile_cancel_btn"):
                    _close_editor()
                save = st.button("Save changes", icon=":material/check:", key="profile_save_btn", type="primary")
            if save:
                if not draft["name"]:
                    st.error("Display name cannot be empty.")
                    return
                with st.spinner("Saving changes…"):
                    success, msg = save_details(uid=user.get("uid"), id_token=user.get("idToken"), **draft)
                if success:
                    st.session_state.user_profile = dict(draft, uid=user.get("uid"), exists=True)
                    st.toast("Profile updated successfully!", icon="✅")
                    _close_editor()
                else:
                    st.error(msg)
