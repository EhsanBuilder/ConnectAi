import base64
import json
import os
import random
import re
import time
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

import requests
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw, ImageOps
from st_keyup import st_keyup

import ai  # noqa: F401
import api_client
import database
import finance_queries
import logger
from calendar_service import create_calendar_event
from google_auth import create_google_flow
from translations import configure_language, t, tf
from translations import nt, ntf
#translate
def pretty(text):
    # خط تیره رو حذف کن و حرف اول هر کلمه رو بزرگ کن
    return text.replace("-", " ").title()


# =========================================================
# CONFIG
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SESSION_FILE = os.path.join(BASE_DIR, "session.json")
GOOGLE_STATE_FILE = os.path.join(BASE_DIR, "google_oauth_state.json")
CSS_FILE = os.path.join(BASE_DIR, "mobile.css")
IRAN_FLAG_FILE = os.path.join(BASE_DIR, "assets", "iran_lion_sun.webp")
AVATAR_DIR = os.path.join(BASE_DIR, "avatars")

APP_VERSION = "0.1.1"

st.set_page_config(
    page_title="Custap",
    page_icon=None,
    layout="wide",
)

os.makedirs(AVATAR_DIR, exist_ok=True)


# =========================================================
# DATABASE
# =========================================================

database.init_db()

try:
    database.init_finance_tables()
except Exception as e:
    logger.log_error(f"Finance init error: {e}")
    st.error(f"Finance database error: {e}")


# =========================================================
# CSS
# =========================================================

if os.path.exists(CSS_FILE):
    try:
        with open(CSS_FILE, "r", encoding="utf-8") as file:
            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True,
            )
    except Exception as e:
        logger.log_error(f"Failed to load CSS: {e}")


# =========================================================
# SESSION FILE
# =========================================================

def save_session(user):
    try:
        with open(SESSION_FILE, "w", encoding="utf-8") as file:
            json.dump(user, file, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        logger.log_error(f"Failed to save session: {e}")
        return False


def load_session():
    if not os.path.exists(SESSION_FILE):
        return None

    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as e:
        logger.log_error(f"Failed to load session: {e}")
        return None


def clear_session():
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
    except Exception as e:
        logger.log_error(f"Failed to clear session: {e}")


# =========================================================
# GOOGLE OAUTH STATE
# =========================================================

def save_google_state(state, code_verifier=None):
    try:
        data = {
            "state": state,
            "code_verifier": code_verifier,
            "created_at": time.time(),
        }
        with open(GOOGLE_STATE_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        logger.log_error(f"Failed to save Google OAuth state: {e}")
        return False


def clear_google_state():
    try:
        if os.path.exists(GOOGLE_STATE_FILE):
            os.remove(GOOGLE_STATE_FILE)
    except Exception as e:
        logger.log_error(f"Failed to clear Google OAuth state: {e}")


def load_google_state():
    if not os.path.exists(GOOGLE_STATE_FILE):
        return None

    try:
        with open(GOOGLE_STATE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if time.time() - data.get("created_at", 0) > 600:
            clear_google_state()
            return None

        return {
            "state": data.get("state"),
            "code_verifier": data.get("code_verifier"),
        }
    except Exception as e:
        logger.log_error(f"Failed to load Google OAuth state: {e}")
        return None


# =========================================================
# SESSION STATE
# =========================================================

if "logged_in" not in st.session_state:
    saved_user = load_session()

    if saved_user:
        st.session_state.logged_in = True
        st.session_state.user = saved_user
    else:
        st.session_state.logged_in = False
        st.session_state.user = None


DEFAULTS = {
    "page": "dashboard",
    "settings_section": "profile",
    "workspace_id": None,
    "language": "🇺🇸 English",
    "ai_results": {},
    "editing_contact_id": None,
    "selected_contact_id": None,
    "mobile_menu_open": False,
    "google_state": None,
    "google_code_verifier": None,
    "calendar_contact_id": None,
    "calendar_form_open": False,
    "contact_selected_message": None,
    "greeting_seed": None,
    "deleting_contact_id": None,
    "finance_action": "report",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# LANGUAGE
# =========================================================

def set_language(language_value):
    st.session_state.language = language_value
    st.rerun()


def load_iran_flag():
    if not os.path.exists(IRAN_FLAG_FILE):
        return None

    try:
        return Image.open(IRAN_FLAG_FILE)
    except Exception as e:
        logger.log_error(f"Failed to load Iran flag: {e}")
        return None


language = st.session_state.language

language_col = st.columns([8, 2])[1]

with language_col:

    if language == "🇮🇷 فارسی":

        flag_col, menu_col = st.columns([1, 5], vertical_alignment="center")

        with flag_col:
            iran_flag = load_iran_flag()
            if iran_flag:
                st.image(iran_flag, width=38)

        with menu_col:
            with st.popover("فارسی ", use_container_width=True):
                st.markdown("### 🌐 زبان")
                st.caption("انتخاب زبان")

                if st.button(
                    "🇺🇸 English",
                    use_container_width=True,
                    key="language_en_fa",
                ):
                    set_language("🇺🇸 English")

                if st.button(
                    "🇪🇸 Español",
                    use_container_width=True,
                    key="language_es_fa",
                ):
                    set_language("🇪🇸 Español")

    elif language == "🇺🇸 English":

        with st.popover("🇺🇸 English ", use_container_width=True):
            st.markdown("### 🌐 Language")
            st.caption("Choose your language")

            if st.button(
                "فارسی",
                use_container_width=True,
                key="language_fa_en",
            ):
                set_language("🇮🇷 فارسی")

            if st.button(
                "🇪🇸 Español",
                use_container_width=True,
                key="language_es_en",
            ):
                set_language("🇪🇸 Español")

    else:

        with st.popover("🇪🇸 Español ", use_container_width=True):
            st.markdown("### 🌐 Idioma")
            st.caption("Elige tu idioma")

            if st.button(
                "فارسی",
                use_container_width=True,
                key="language_fa_es",
            ):
                set_language("🇮🇷 فارسی")

            if st.button(
                "🇺🇸 English",
                use_container_width=True,
                key="language_en_es",
            ):
                set_language("🇺🇸 English")


if language == "🇮🇷 فارسی":
    current_language = "fa"
elif language == "🇺🇸 English":
    current_language = "en"
else:
    current_language = "es"

configure_language(current_language)


# =========================================================
# HELPERS
# =========================================================

def enable_enter_to_next():
    components.html(
        """
        <script>
        const doc = window.parent.document;

        if (!doc.__enterNextInstalled) {
            doc.__enterNextInstalled = true;

            doc.addEventListener("keydown", function (e) {
                if (e.key !== "Enter") return;

                const el = e.target;
                if (el.tagName !== "INPUT") return;

                const form = el.closest('[data-testid="stForm"]');
                if (!form) return;

                const fields = Array.from(
                    form.querySelectorAll(
                        'input:not([type="checkbox"]):not([role="combobox"]):not([disabled]), textarea'
                    )
                );

                const index = fields.indexOf(el);
                if (index === -1) return;

                if (index === fields.length - 1) return;

                e.preventDefault();
                e.stopPropagation();
                fields[index + 1].focus();
            }, true);
        }
        </script>
        """,
        height=0,
    )
def get_contact_display_name(contact):
    name = (contact["name"] or "").strip()

    if name:
        return name

    if current_language == "fa":
        return "مخاطب بدون نام"
    elif current_language == "es":
        return "Contacto sin nombre"
    else:
        return "Unknown Contact"


def load_svg_icon(path, size=20):
    with open(path, "r", encoding="utf-8") as file:
        svg = file.read()

    encoded = base64.b64encode(svg.encode("utf-8")).decode("utf-8")

    return f"""
        <img
            src="data:image/svg+xml;base64,{encoded}"
            width="{size}"
            height="{size}"
            style="vertical-align: middle;"
        />
    """


# =========================================================
# GREETING
# =========================================================

GREETINGS = {
    "morning": {
        "fa": [
            "صبح بخیر {name} ☀️",
            "سلام {name}، صبح‌ات بخیر! روز خوبی داشته باشی",
            "صبح‌ات بخیر {name}، آماده‌ای برای یک روز پرانرژی؟",
        ],
        "en": [
            "Good morning, {name} ☀️",
            "Good morning, {name}! Have a great day",
            "Morning, {name}! Ready for an energetic day?",
        ],
        "es": [
            "Buenos días, {name} ☀️",
            "¡Buenos días, {name}! Que tengas un gran día",
            "¡Buen día, {name}! ¿Listo para una jornada llena de energía?",
        ],
    },
    "noon": {
        "fa": [
            "ظهر بخیر {name} 🌤️",
            "سلام {name}، ظهرت بخیر! یک استراحت کوتاه یادت نره",
            "ظهر بخیر {name}، امیدوارم روزت تا اینجا خوب بوده باشه",
        ],
        "en": [
            "Good afternoon, {name} 🌤️",
            "Good afternoon, {name}! Don't forget a short break",
            "Hello, {name}! Hope your day is going well so far",
        ],
        "es": [
            "Buenas tardes, {name} 🌤️",
            "¡Buenas tardes, {name}! No olvides un pequeño descanso",
            "¡Hola, {name}! Espero que tu día vaya bien hasta ahora",
        ],
    },
    "evening": {
        "fa": [
            "عصر بخیر {name} 🌇",
            "سلام {name}، عصرت بخیر! خسته نباشی",
            "عصر بخیر {name}، بریم سراغ پیگیری‌های امروز؟",
        ],
        "en": [
            "Good evening, {name} 🌇",
            "Good evening, {name}! Nice work today",
            "Good evening, {name}! Shall we check today's follow-ups?",
        ],
        "es": [
            "Buenas tardes, {name} 🌇",
            "¡Buenas tardes, {name}! Buen trabajo hoy",
            "¡Buenas tardes, {name}! ¿Revisamos los seguimientos de hoy?",
        ],
    },
    "night": {
        "fa": [
            "شب بخیر {name} 🌙",
            "سلام {name}، شبت بخیر! امیدوارم روز خوبی داشته باشی",
            "شب بخیر {name}، یک نگاه آخر به کارهای امروز بنداز",
        ],
        "en": [
            "Good night, {name} 🌙",
            "Good evening, {name}! I hope you had a good day",
            "Good night, {name}! Take a last look at today's tasks",
        ],
        "es": [
            "Buenas noches, {name} 🌙",
            "¡Buenas noches, {name}! Espero que hayas tenido un buen día",
            "Buenas noches, {name}. Echa un último vistazo a las tareas de hoy",
        ],
    },
}


def get_time_period(hour):
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 16:
        return "noon"
    if 16 <= hour < 20:
        return "evening"
    return "night"


def get_greeting(user, lang):
    period = get_time_period(datetime.now().hour)

    # نام کوچک کاربر (اگر نبود یا "Google User" بود، بدون نام)
    name = ""
    if user:
        full_name = (user.get("name") or "").strip()
        if full_name and full_name != "Google User":
            name = full_name.split()[0]

    # عدد تصادفی فقط یک‌بار در هر ورود ساخته می‌شود
    if st.session_state.get("greeting_seed") is None:
        st.session_state.greeting_seed = random.randint(0, 9999)

    templates = GREETINGS[period][lang]
    template = templates[st.session_state.greeting_seed % len(templates)]

    if name:
        return template.format(name=name)

    for part in ("، {name}", ", {name}", " {name}"):
        template = template.replace(part, "")

    return template.replace("{name}", "")


# =========================================================
# AVATAR
# =========================================================

def save_avatar(user_id, uploaded_file):
    if uploaded_file is None:
        return ""

    try:
        file_extension = uploaded_file.name.split(".")[-1]
        file_path = os.path.join(
            AVATAR_DIR,
            f"user_{user_id}.{file_extension}",
        )

        with open(file_path, "wb") as file:
            file.write(uploaded_file.getbuffer())

        return file_path
    except Exception as e:
        logger.log_error(f"Avatar save error: {e}")
        return ""


def show_avatar(user, size=60):
    import hashlib

    avatar = user.get("avatar", "") if user else ""

    if avatar and os.path.exists(avatar):
        try:
            image = Image.open(avatar)
            st.image(image, width=size)
            return
        except Exception as e:
            logger.log_error(f"Failed to load avatar: {e}")

    name = user.get("name", "").strip() if user else ""
    initial = name[0].upper() if name else "?"

    colors = ["#667eea", "#e74c3c", "#27ae60", "#f39c12", "#e84393"]

    user_id = str(user.get("id", name)) if user else "guest"
    color_index = int(hashlib.md5(user_id.encode()).hexdigest(), 16) % len(colors)
    color = colors[color_index]

    st.markdown(
        f"""
        <div style="
            width:{size}px;
            height:{size}px;
            border-radius:50%;
            background:{color};
            display:flex;
            align-items:center;
            justify-content:center;
            color:white;
            font-size:{size // 2}px;
            font-weight:bold;
        ">
            {initial}
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# REGISTER
# =========================================================

def register_user(name, email, password):
    try:
        result = api_client.register(name, email, password)

        if result.get("status") != "success":
            st.error(result.get("message", t("registration_failed")))
            return

        user_data = result.get("user")

        if not user_data:
            st.error(t("user_info_missing"))
            return

        user_id = user_data["id"]
        workspace_id = database.get_or_create_default_workspace(user_id)

        new_user = {
            "id": user_id,
            "name": name.strip(),
            "email": email.strip().lower(),
            "plan": "free",
        }

        st.session_state.logged_in = True
        st.session_state.user = new_user
        st.session_state.workspace_id = workspace_id

        save_session(new_user)

        st.success(t("register_success"))
        st.rerun()

    except Exception as e:
        logger.log_error(f"Registration error: {e}")
        st.error(tf("registration_error", error=e))


# =========================================================
# GOOGLE CALLBACK
# =========================================================

def handle_google_callback():

    if st.session_state.get("logged_in", False):
        return

    code = st.query_params.get("code")
    state = st.query_params.get("state")

    if not code:
        return

    saved_state = st.session_state.get("google_state")
    saved_code_verifier = st.session_state.get("google_code_verifier")

    saved_data = load_google_state()

    if saved_data:
        if not saved_state:
            saved_state = saved_data.get("state")

        if not saved_code_verifier:
            saved_code_verifier = saved_data.get("code_verifier")

    if not saved_state:
        st.error(t("google_state_not_found"))
        clear_google_state()
        st.query_params.clear()
        return

    if state != saved_state:
        st.error(t("google_state_mismatch"))
        clear_google_state()
        st.query_params.clear()
        return

    if not saved_code_verifier:
        st.error(t("google_verifier_missing"))
        clear_google_state()
        st.query_params.clear()
        return

    try:
        flow = create_google_flow()
        flow.code_verifier = saved_code_verifier

        authorization_response = (
            "http://localhost:8501/?"
            + urlencode({"code": code, "state": state})
        )

        flow.fetch_token(authorization_response=authorization_response)

        credentials = flow.credentials

        if not credentials or not credentials.token:
            st.error(t("google_token_failed"))
            clear_google_state()
            st.query_params.clear()
            return

        response = requests.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {credentials.token}"},
            timeout=10,
        )

        if response.status_code != 200:
            st.error(t("google_userinfo_failed"))
            clear_google_state()
            st.query_params.clear()
            return

        google_user = response.json()

        google_name = (
            google_user.get("name")
            or google_user.get("given_name")
            or "Google User"
        )
        google_email = google_user.get("email")

        if not google_email:
            st.error(t("google_email_missing"))
            clear_google_state()
            st.query_params.clear()
            return

        result = api_client.google_login(google_name, google_email)

        if result.get("status") != "success":
            st.error(result.get("message", t("google_login_failed")))
            clear_google_state()
            st.query_params.clear()
            return

        google_user_data = result.get("user")

        google_user_data = result.get("user")

        if not google_user_data:
            st.error(t("user_info_missing"))
            clear_google_state()
            st.query_params.clear()
            return

        workspace_id = result.get("workspace_id")

        if not workspace_id:
            workspace_id = database.get_or_create_default_workspace(
                google_user_data["id"]
            )

        # DEBUG
        st.write("DEBUG USER ID:", google_user_data["id"])
        st.write("DEBUG WORKSPACE ID:", workspace_id)

        credentials_saved = database.save_google_credentials(
            user_id=google_user_data["id"],
            workspace_id=workspace_id,
            access_token=credentials.token,
            refresh_token=credentials.refresh_token,
            token_uri=credentials.token_uri,
            client_id=credentials.client_id,
            client_secret=credentials.client_secret,
            scopes=credentials.scopes or [],
        )

        check = database.get_google_credentials(
            google_user_data["id"],
            workspace_id
        )

        st.write("DEBUG CREDENTIALS FOUND:", check is not None)


        if not credentials_saved:
            st.error(t("google_access_save_failed"))
            clear_google_state()
            st.query_params.clear()
            return

        st.session_state.logged_in = True
        st.session_state.user = google_user_data
        st.session_state.workspace_id = workspace_id

        save_session(google_user_data)

        clear_google_state()

        st.session_state.google_state = None
        st.session_state.google_code_verifier = None

        st.query_params.clear()

        st.success(t("google_login_success"))
        st.rerun()

    except Exception as e:
        logger.log_error(f"Google OAuth error: {e}")
        clear_google_state()
        st.error(tf("google_connection_error", error=e))


handle_google_callback()


# =========================================================
# LOGIN / REGISTER
# =========================================================

if not st.session_state.logged_in:

    tab_login, tab_register = st.tabs(
        [
            t("login").replace("🔐 ", ""),
            t("register").replace("📝 ", ""),
        ]
    )

    # ---------------- LOGIN TAB ----------------
    with tab_login:
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:10px;">
                <span style="font-size:2rem; font-weight:700;">
                    {t("login").replace("🔐 ", "")}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        login_email = st.text_input(t("email"), key="login_email")

        login_password = st.text_input(
            t("password"),
            type="password",
            key="login_password",
        )

        if st.button(
            t("login").replace("🔐 ", ""),
            use_container_width=True,
            key="normal_login_button",
        ):
            try:
                result = api_client.login(login_email, login_password)

                if result.get("status") == "success":
                    logged_user = result["user"]

                    workspace_id = database.get_or_create_default_workspace(
                        logged_user["id"]
                    )

                    st.session_state.logged_in = True
                    st.session_state.user = logged_user
                    st.session_state.workspace_id = workspace_id

                    save_session(logged_user)

                    st.success(t("login_success"))
                    st.rerun()
                else:
                    st.error(result.get("message", t("login_error")))

            except Exception as e:
                logger.log_error(f"Login error: {e}")
                st.error(tf("login_error_exception", error=e))

        if st.button(
            t("google_login"),
            use_container_width=True,
            key="google_login_button",
        ):
            try:
                flow = create_google_flow()

                authorization_url, state = flow.authorization_url(
                    access_type="offline",
                    include_granted_scopes="true",
                    prompt="consent",
                )

                code_verifier = getattr(flow, "code_verifier", None)

                if not code_verifier:
                    st.error(t("google_security_failed"))
                else:
                    st.session_state.google_state = state
                    st.session_state.google_code_verifier = code_verifier

                    if save_google_state(state, code_verifier):
                        st.link_button(
                            t("continue_google"),
                            authorization_url,
                            use_container_width=True,
                        )
                    else:
                        st.error(t("google_security_save_failed"))

            except Exception as e:
                logger.log_error(f"Google authorization error: {e}")
                st.error(tf("google_login_error", error=e))

    # ---------------- REGISTER TAB ----------------
    with tab_register:

        st.title(t("register"))

        st.markdown(
            f'<div style="display:flex;align-items:center;gap:8px;">'
            f'{load_svg_icon(os.path.join(BASE_DIR, "icons", "user.svg"), 20)}'
            f'<span>{t("name")}</span></div>',
            unsafe_allow_html=True,
        )

        reg_name = st.text_input(
            t("name"),
            label_visibility="collapsed",
            key="reg_name",
        )

        st.markdown(
            f'<div style="display:flex;align-items:center;gap:8px;">'
            f'<span>✉️</span><span>{t("email")}</span></div>',
            unsafe_allow_html=True,
        )

        reg_email = st.text_input(
            t("email"),
            label_visibility="collapsed",
            key="reg_email",
        )

        reg_password = st.text_input(
            t("password"),
            type="password",
            key="reg_password",
        )

        reg_confirm = st.text_input(
            t("confirm_password"),
            type="password",
            key="reg_confirm",
        )

        terms = st.checkbox(t("terms"), key="terms_checkbox")

        if st.button(
            t("register").replace("📝 ", ""),
            use_container_width=True,
            key="register_button",
        ):
            if not reg_name.strip():
                st.warning(t("name_required"))
            elif not reg_email.strip():
                st.warning(t("email_required"))
            elif not reg_password:
                st.warning(t("password_required"))
            elif reg_password != reg_confirm:
                st.error(t("passwords_mismatch"))
            elif not terms:
                st.warning(t("terms_required"))
            else:
                register_user(reg_name, reg_email, reg_password)

    st.stop()


# =========================================================
# CURRENT USER
# =========================================================

user = st.session_state.user

if not user:
    st.session_state.logged_in = False
    st.rerun()


def safe_log(action, details=""):
    try:
        database.log_activity(
            user["id"],
            st.session_state.workspace_id,
            action,
            details,
        )
    except Exception as e:
        logger.log_error(f"Activity log error: {e}")


if not st.session_state.workspace_id and user:
    st.session_state.workspace_id = database.get_or_create_default_workspace(
        user["id"]
    )


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    show_avatar(user, 65)
    st.write(f"**{user.get('name', '')}**")
    st.caption(user.get("email", ""))
    st.divider()

    current_page = st.session_state.get("page", "dashboard")

    menu_items = [
        ("dashboard", "nav_dashboard", ":material/dashboard:"),
        ("contacts", "nav_contacts", ":material/business_center:"),
        ("add_contact", "nav_add_contact", ":material/person_add:"),
        ("activity", "nav_activity", ":material/calendar_month:"),
        ("finance", "nav_finance", ":material/account_balance_wallet:"),
        ("settings", "nav_settings", ":material/settings:"),
    ]

    for page_name, button_key, icon_name in menu_items:
        label = t(page_name)
        label = re.sub(r"^[^\w\s]+\s*", "", label)

        if st.button(
            label,
            icon=icon_name,
            use_container_width=True,
            key=button_key,
            type="primary" if current_page == page_name else "secondary",
        ):
            st.session_state.page = page_name
            st.session_state.editing_contact_id = None
            st.rerun()

    st.divider()

    if st.button(
        t("logout"),
        icon=":material/logout:",
        use_container_width=True,
        key="logout_button",
    ):
        clear_session()
        clear_google_state()
        st.session_state.greeting_seed = None
        st.session_state.logged_in = False
        st.session_state.user = None
        st.session_state.workspace_id = None
        st.session_state.google_state = None
        st.session_state.google_code_verifier = None
        st.session_state.calendar_contact_id = None
        st.session_state.calendar_form_open = False
        st.rerun()


# =========================================================
# HEADER
# =========================================================

st.title(t("title"))
st.markdown(
    f"<p style='margin-inline-start: 2px; color: gray; font-size: 14px;'>{t('subtitle')}</p>",
    unsafe_allow_html=True,
)


# =========================================================
# PAGES
# =========================================================

page = st.session_state.page

# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------


if page == "dashboard":
    st.subheader(get_greeting(user, current_language))

    stats = database.get_dashboard_stats(
        user["id"],
        st.session_state.workspace_id,
    )

    contacts = database.get_contacts(
        user["id"],
        st.session_state.workspace_id,
    )

    if not contacts:

        empty_states = {
            "en": {
                "title": "Your workspace is ready!",
                "text": "Start building your customer database by adding your first contact.",
                "button": "＋ Add Your First Contact",
            },
            "fa": {
                "title": "فضای کاری شما آماده است!",
                "text": "با افزودن اولین مخاطب، مدیریت مشتریان خود را شروع کنید.",
                "button": "＋ افزودن اولین مخاطب",
            },
            "es": {
                "title": "¡Tu espacio de trabajo está listo!",
                "text": "Comienza a crear tu base de clientes agregando tu primer contacto.",
                "button": "＋ Agregar primer contacto",
            },
        }

        empty = empty_states.get(
            current_language,
            empty_states["en"],
        )

        with st.container(border=True):
            st.markdown(f"### 👋 {empty['title']}")
            st.write(empty["text"])

            if st.button(
                empty["button"],
                type="primary",
                use_container_width=True,
                key="empty_add_contact",
            ):
                st.session_state.page = "add_contact"
                st.rerun()

        st.divider()

    # ادامه کد قبلی از اینجا


    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        st.metric(f":material/groups: {t('total_contacts')}", stats["total"])

    with c2:
        st.metric(f":material/star: {t('vip')}", stats["vip"])

    with c3:
        st.metric(
            f":material/business_center: {t('business_contacts')}",
            stats["work"],
        )

    with c4:
        st.metric(f":material/calendar_month: {t('today')}", stats["today"])

    with c5:
        st.metric(f":material/warning: {t('overdue')}", stats["late"])

    st.divider()
    st.subheader(t("today_suggestions"))

    today = date.today()
    followups = []

    for contact in contacts:
        followup = contact["followup"]

        if not followup:
            continue

        try:
            followup_date = date.fromisoformat(followup)
        except (ValueError, TypeError):
            continue

        if followup_date <= today:
            followups.append(contact)

    if not followups:
        st.success(t("no_followups"))
    else:
        for contact in followups[:5]:
            with st.container(border=True):
                st.write(f"👤 **{contact['name']}**")
                st.caption(f"📅 {t('followup')}: {contact['followup']}")

                if st.button(
                    t("view_contact"),
                    key=f"dash_{contact['id']}",
                ):
                    st.session_state.selected_contact_id = contact["id"]
                    st.session_state.contact_selected_message = contact["name"]
                    st.session_state.page = "contacts"
                    st.rerun()

    st.divider()
    st.subheader(t("latest_contacts"))

    if not contacts:
        st.info(t("no_contacts_yet"))
    else:
        for contact in contacts[:10]:
            col1, col2, col3 = st.columns([4, 3, 1])

            with col1:
                vip = "⭐" if contact["vip"] else ""
                st.write(f"**{get_contact_display_name(contact)}** {vip}")

            with col2:
                st.caption(contact["phone"])

            with col3:
                if st.button("👁️", key=f"view_{contact['id']}"):
                    st.session_state.selected_contact_id = contact["id"]
                    st.session_state.contact_selected_message = contact["name"]
                    st.session_state.page = "contacts"
                    st.rerun()


# ---------------------------------------------------------
# CONTACTS
# ---------------------------------------------------------

elif page == "contacts":
    st.header(t("contacts"))
    st.caption(nt("contacts_subtitle"))

    search = st_keyup(
        nt("search_contact"),
        placeholder=nt("search_placeholder"),
        debounce=300,
        key="contact_search",
    )

    contacts = database.get_contacts(
        user_id=user["id"],
        workspace_id=st.session_state.workspace_id,
        search=(search or "").strip(),
    )

    st.caption(ntf("contacts_count", count=len(contacts)))
    st.divider()

    if not contacts:
        st.info(nt("no_contacts_found"))
    else:
        for contact in contacts:
            with st.container(border=True):
                col1, col2 = st.columns([3, 2])

                with col1:
                    vip = " ⭐" if contact["vip"] else ""
                    st.subheader(f"{get_contact_display_name(contact)}{vip}")

                    if contact["phone"]:
                        st.write(f"📞 {contact['phone']}")

                    if contact["email"]:
                        st.write(f"📧 {contact['email']}")

                with col2:
                    if contact["contact_type"] == "work":
                        st.caption(nt("type_work"))
                    else:
                        st.caption(nt("type_personal"))

                    budget = contact["budget"]
                    if budget:
                        try:
                            budget = f"{int(budget):,}"
                        except (ValueError, TypeError):
                            pass
                        st.write(ntf("budget_line", budget=budget))

                    if contact["followup"]:
                        st.write(
                            ntf("followup_line", date=contact["followup"])
                        )

                    if contact["note"]:
                        st.write(f"📝 {contact['note']}")

                btn1, btn2, btn3 = st.columns(3)

                with btn1:
                    if st.button(
                        t("edit"),
                        use_container_width=True,
                        key=f"edit_{contact['id']}",
                    ):
                        st.session_state.editing_contact_id = contact["id"]
                        st.session_state.calendar_form_open = False
                        st.rerun()

                with btn2:
                    if st.button(
                        t("new_meeting"),
                        use_container_width=True,
                        key=f"meeting_{contact['id']}",
                    ):
                        st.session_state.calendar_contact_id = contact["id"]
                        st.session_state.calendar_form_open = True
                        st.session_state.editing_contact_id = None
                        st.rerun()

                with btn3:
                    if st.button(
                        t("delete"),
                        use_container_width=True,
                        key=f"delete_{contact['id']}",
                    ):
                        st.session_state.deleting_contact_id = contact["id"]
                        st.session_state.editing_contact_id = None
                        st.session_state.calendar_form_open = False
                        st.rerun()

                if st.session_state.deleting_contact_id == contact["id"]:
                    st.warning(
                        ntf("confirm_delete", name=contact["name"])
                    )

                    yes_col, no_col = st.columns(2)

                    with yes_col:
                        if st.button(
                            nt("yes_delete"),
                            type="primary",
                            use_container_width=True,
                            key=f"confirm_delete_{contact['id']}",
                        ):
                            database.delete_contact(
                                contact["id"],
                                user["id"],
                                st.session_state.workspace_id,
                            )

                            safe_log("مخاطب حذف شد", contact["name"])

                            st.session_state.deleting_contact_id = None
                            st.rerun()

                    with no_col:
                        if st.button(
                            t("cancel"),
                            use_container_width=True,
                            key=f"cancel_delete_{contact['id']}",
                        ):
                            st.session_state.deleting_contact_id = None
                            st.rerun()

    # ---------------- CREATE MEETING FORM ----------------
    if st.session_state.get("calendar_form_open", False):

        meeting_contact_id = st.session_state.get("calendar_contact_id")

        if meeting_contact_id:
            meeting_contact = database.get_contact(
                meeting_contact_id,
                user["id"],
                st.session_state.workspace_id,
            )

            if meeting_contact:
                st.divider()
                st.subheader(tf("meeting_for", name=meeting_contact["name"]))

                with st.form("create_meeting_form"):

                    meeting_title = st.text_input(
                        t("meeting_title"),
                        value=tf(
                            "meeting_default_title",
                            name=meeting_contact["name"],
                        ),
                    )

                    meeting_date = st.date_input(
                        t("meeting_date"),
                        value=date.today() + timedelta(days=1),
                    )

                    mcol1, mcol2 = st.columns(2)

                    with mcol1:
                        start_time = st.time_input(
                            t("start_time"),
                            value=datetime.now().replace(
                                hour=10, minute=0, second=0
                            ).time(),
                        )

                    with mcol2:
                        end_time = st.time_input(
                            t("end_time"),
                            value=datetime.now().replace(
                                hour=11, minute=0, second=0
                            ).time(),
                        )

                    meeting_description = st.text_area(
                        t("description"),
                        value=tf(
                            "meeting_default_description",
                            name=meeting_contact["name"],
                        ),
                    )

                    meeting_submitted = st.form_submit_button(
                        t("create_meeting"),
                        use_container_width=True,
                    )

                if meeting_submitted:

                    if end_time <= start_time:
                        st.error(t("end_time_error"))
                    else:
                        start_datetime = datetime.combine(
                            meeting_date, start_time
                        ).isoformat()

                        end_datetime = datetime.combine(
                            meeting_date, end_time
                        ).isoformat()

                        result = create_calendar_event(
                            user_id=user["id"],
                            workspace_id=st.session_state.workspace_id,
                            title=meeting_title,
                            start_datetime=start_datetime,
                            end_datetime=end_datetime,
                            description=meeting_description,
                        )

                        if result["success"]:
                            safe_log(
                                "جلسه ساخته شد",
                                f"{meeting_title} - {meeting_contact['name']}",
                            )
                            st.success(nt("meeting_created"))

                            if result.get("event_link"):
                                st.markdown(
                                    f"[{nt('view_meeting')}]({result['event_link']})"
                                )

                            st.session_state.calendar_form_open = False
                            st.session_state.calendar_contact_id = None
                            st.rerun()
                        else:
                            st.error(result["message"])

    # ---------------- EDIT CONTACT ----------------
    if st.session_state.editing_contact_id:
        contact = database.get_contact(
            st.session_state.editing_contact_id,
            user["id"],
            st.session_state.workspace_id,
        )

        if contact:
            contact = dict(contact)

            st.divider()
            st.subheader(tf("edit_contact", name=contact["name"]))

            edit_name = st.text_input(
                t("name"),
                value=contact.get("name", ""),
                key="edit_name",
            )
            edit_email = st.text_input(
                t("email"),
                value=contact.get("email", ""),
                key="edit_email",
            )
            edit_phone = st.text_input(
                t("phone"),
                value=contact.get("phone", ""),
                key="edit_phone",
            )
            edit_note = st.text_area(
                t("note"),
                value=contact.get("note", ""),
                key="edit_note",
            )
            edit_budget = st.text_input(
                t("budget"),
                value=str(contact.get("budget") or ""),
                key="edit_budget",
            )
            edit_followup = st.date_input(
                t("followup"),
                value=(
                    date.fromisoformat(contact["followup"])
                    if contact.get("followup")
                    else date.today()
                ),
                key="edit_followup",
            )
            edit_type = st.selectbox(
                t("contact_type"),
                [t("personal"), t("work")],
                index=1 if contact.get("contact_type") == "work" else 0,
                key="edit_contact_type",
            )
            database_type = "work" if edit_type == t("work") else "personal"

            edit_vip = st.checkbox(
                t("vip"),
                value=bool(contact.get("vip")),
                key="edit_vip",
            )

            ecol1, ecol2 = st.columns(2)

            with ecol1:
                if st.button(
                    t("save_changes"),
                    use_container_width=True,
                    key="save_edit_contact",
                ):
                    try:
                        database.update_contact(
                            contact_id=contact["id"],
                            user_id=user["id"],
                            name=edit_name,
                            email=edit_email,
                            phone=edit_phone,
                            note=edit_note,
                            followup=edit_followup.isoformat(),
                            budget=edit_budget,
                            contact_type=database_type,
                            vip=1 if edit_vip else 0,
                            workspace_id=st.session_state.workspace_id,
                        )
                        safe_log("مخاطب ویرایش شد", edit_name)
                        st.success(t("contact_updated"))
                        st.session_state.editing_contact_id = None
                        st.rerun()
                    except Exception as e:
                        logger.log_error(f"Update contact error: {e}")
                        st.error(tf("edit_failed", error=e))

            with ecol2:
                if st.button(
                    t("cancel"),
                    use_container_width=True,
                    key="cancel_edit_contact",
                ):
                    st.session_state.editing_contact_id = None
                    st.rerun()


# ---------------------------------------------------------
# ADD CONTACT
# ---------------------------------------------------------



elif page == "add_contact":
    st.header(t("add_contact"))

    # Budget state
    if "budget_input" not in st.session_state:
        st.session_state.budget_input = 0

    def set_budget(amount):
        st.session_state.budget_input = amount

    # Contact fields
    new_name = st.text_input(t("name"))
    new_email = st.text_input(t("email"))
    new_phone = st.text_input(t("phone"))
    new_note = st.text_area(t("note"))

    # Budget section
    budget_col, preset_col = st.columns([8, 1], vertical_alignment="bottom")

    with budget_col:
        st.number_input(
            "Budget (USD)",
            min_value=0,
            step=100,
            key="budget_input",
        )

    with preset_col:
        with st.popover("▾", use_container_width=True):
            for amount in [100, 500, 1000, 2500, 5000, 10000]:
                st.button(
                    f"${amount:,}",
                    key=f"budget_preset_{amount}",
                    on_click=set_budget,
                    args=(amount,),
                    use_container_width=True,
                )

    new_followup = st.date_input(
        t("followup"),
        value=date.today() + timedelta(days=1),
    )

    new_type = st.selectbox(
        t("contact_type"),
        ["Lead", "Prospect", "Customer", "Partner", "Supplier", "Investor", "Personal", "Other"],
        index=0,
        format_func=lambda x: t(x.lower()),
    )

    new_vip = st.checkbox(t("vip"))

    submitted = st.button(t("add_contact"), use_container_width=True)

    if submitted:
        if not new_email.strip() and not new_phone.strip():
            st.warning("Please enter at least a phone number or email.")
        else:
            try:
                database.add_contact(
                    user_id=user["id"],
                    name=new_name.strip(),
                    email=new_email.strip(),
                    phone=new_phone.strip(),
                    note=new_note.strip(),
                    followup=new_followup.isoformat(),
                    vip=1 if new_vip else 0,
                    workspace_id=st.session_state.workspace_id,
                    budget=st.session_state.budget_input,
                    contact_type=new_type,
                )

                safe_log("مخاطب اضافه شد", new_name.strip())
                st.session_state.contact_added_ok = True
                st.session_state.budget_input = 0
                st.rerun()

            except Exception as e:
                logger.log_error(f"Add contact error: {e}")
                st.error(tf("add_contact_failed", error=e))

    if st.session_state.pop("contact_added_ok", False):
        st.success(nt("contact_added"))

elif page == "activity":
    is_fa = st.session_state.language == "🇮🇷 فارسی"
    is_en = st.session_state.language == "🇺🇸 English"

    english_actions = {
        "مخاطب حذف شد": "Contact deleted",
        "جلسه ساخته شد": "Meeting created",
        "مخاطب ویرایش شد": "Contact updated",
        "مخاطب اضافه شد": "Contact added",
    }

    st.title("فعالیت‌ها" if is_fa else "Activity")

    logs = database.get_activity_logs(
        user["id"],
        st.session_state.workspace_id,
    )

    if not logs:
        st.info("هنوز فعالیتی ثبت نشده است." if is_fa else "No activity yet.")
    else:
        for log in logs:
            action = log["action"]

            if is_en:
                if action.endswith("ثبت شد"):
                    if "هزینه" in action or "Expense" in action or "Gasto" in action:
                        action = "Expense recorded"
                    elif "درآمد" in action or "Income" in action or "Ingreso" in action:
                        action = "Income recorded"
                else:
                    action = english_actions.get(action, action)

            st.write(f"**{action}**")
            if log["details"]:
                st.write(log["details"])
            from datetime import datetime

            try:
                when = datetime.fromisoformat(str(log["created_at"]))
                if is_fa:
                    st.caption(when.strftime("%Y/%m/%d - %H:%M"))
                else:
                    st.caption(when.strftime("%b %d, %Y - %H:%M"))
            except ValueError:
                st.caption(str(log["created_at"]))
            st.divider()
# ---------------------------------------------------------
# FINANCE
# ---------------------------------------------------------

elif page == "finance":
    st.header(t("finance"))

    fcol1, fcol2, fcol3 = st.columns(3)

    with fcol1:
        if st.button(nt("add_income"), use_container_width=True):
            st.session_state.finance_action = "income"

    with fcol2:
        if st.button(nt("add_expense"), use_container_width=True):
            st.session_state.finance_action = "expense"

    with fcol3:
        if st.button(nt("finance_report"), use_container_width=True):
            st.session_state.finance_action = "report"

    action = st.session_state.get("finance_action", "report")

    if action in ("income", "expense"):
        is_income = action == "income"
        label = nt("income") if is_income else nt("expense")

        st.subheader(ntf("register_label", label=label))

        with st.form(f"{action}_form"):
            amount = st.number_input(
                ntf("amount_label", label=label),
                min_value=0,
                step=1000,
            )
            title = st.text_input(ntf("title_label", label=label))
            category = st.text_input(nt("category"))
            transaction_date = st.date_input(nt("date"))
            description = st.text_area(nt("description_optional"))

            submit = st.form_submit_button(
                ntf("register_label", label=label),
                use_container_width=True,
            )

        if submit:
            if not title.strip():
                st.warning(nt("title_required"))
            elif not category.strip():
                st.warning(nt("category_required"))
            elif amount <= 0:
                st.warning(nt("amount_positive"))
            else:
                try:
                    category_id = finance_queries.get_or_create_finance_category(
                        st.session_state.workspace_id,
                        category.strip(),
                        action,
                    )

                    database.add_finance_transaction(
                        user_id=user["id"],
                        workspace_id=st.session_state.workspace_id,
                        transaction_type=action,
                        amount=int(amount),
                        title=title.strip(),
                        category_id=category_id,
                        description=description,
                        transaction_date=str(transaction_date),
                    )

                    safe_log(
                        f"{label} ثبت شد",
                        f"{title.strip()} - {int(amount):,}",
                    )

                    st.success(ntf("saved_ok", label=label))

                except Exception as e:
                    logger.log_error(f"Finance save error: {e}")
                    st.error(ntf("save_failed", error=e))

    elif action == "report":
        st.subheader(nt("finance_report"))

        try:
            summary = finance_queries.get_finance_summary(
                user["id"],
                st.session_state.workspace_id,
            )

            r1, r2, r3 = st.columns(3)
            r1.metric(nt("total_income"), f"{summary['income']:,}")
            r2.metric(nt("total_expense"), f"{summary['expense']:,}")
            r3.metric(nt("profit"), f"{summary['profit']:,}")

        except Exception as e:
            logger.log_error(f"Finance report error: {e}")
            st.error(nt("finance_error"))


# --------------------- ------------------------------------
# SETTINGS
# ---------------------------------------------------------

elif page == "settings":
    st.header(t("profile"))

    col1, col2 = st.columns([1, 3])

    with col1:
        show_avatar(user, 100)

        uploaded_avatar = st.file_uploader(
            nt("change_avatar"),
            type=["png", "jpg", "jpeg"],
        )

        if uploaded_avatar:
            avatar_id = f"{uploaded_avatar.name}-{uploaded_avatar.size}"

            if st.session_state.get("last_avatar") != avatar_id:
                try:
                    avatar_path = os.path.join(
                        AVATAR_DIR,
                        f"user_{user['id']}.png",
                    )

                    image = Image.open(uploaded_avatar)
                    image = ImageOps.exif_transpose(image).convert("RGBA")

                    SIZE = 512
                    image = ImageOps.fit(
                        image,
                        (SIZE, SIZE),
                        Image.LANCZOS,
                    )

                    mask = Image.new("L", (SIZE * 4, SIZE * 4), 0)
                    ImageDraw.Draw(mask).ellipse(
                        (0, 0, SIZE * 4, SIZE * 4),
                        fill=255,
                    )
                    mask = mask.resize((SIZE, SIZE), Image.LANCZOS)
                    image.putalpha(mask)

                    image.save(avatar_path)

                    database.update_user_avatar(user["id"], avatar_path)
                    user["avatar"] = avatar_path
                    st.session_state.user = user
                    save_session(user)

                    st.session_state.last_avatar = avatar_id
                    st.rerun()

                except Exception as e:
                    logger.log_error(f"Avatar update error: {e}")
                    st.error(tf("avatar_update_failed", error=e))

    with col2:
        st.subheader(t("account_info"))
        st.write(f"**{t('name')}:** {user.get('name', '')}")
        st.write(f"**{t('email')}:** {user.get('email', '')}")
        st.write(f"**{t('plan')}:** {user.get('plan', 'free')}")