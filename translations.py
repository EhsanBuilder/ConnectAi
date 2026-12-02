import streamlit as st

NEW_TEXTS = {
    "fa": {
        "contacts_subtitle": "مخاطبین خود را جستجو و مدیریت کنید.",
        "search_contact": "🔎 جستجوی مخاطب",
        "search_placeholder": "نام، شماره یا ایمیل...",
        "contacts_count": "تعداد مخاطبین: {count}",
        "no_contacts_found": "هنوز مخاطبی پیدا نشد.",
        "type_work": "💼 کاری",
        "type_personal": "👤 شخصی",
        "budget_line": "💰 بودجه: {budget}",
        "followup_line": "📅 پیگیری: {date}",
        "confirm_delete": "مخاطب «{name}» حذف شود؟",
        "yes_delete": "بله، حذف کن",
        "meeting_created": "جلسه با موفقیت ساخته شد!",
        "view_meeting": "مشاهده جلسه در Google Calendar",
        "contact_added": "مخاطب با موفقیت اضافه شد!",
        "change_avatar": "تغییر تصویر پروفایل",
        "add_income": "ثبت درآمد",
        "add_expense": "ثبت هزینه",
        "finance_report": "گزارش مالی",
        "income": "درآمد",
        "expense": "هزینه",
        "register_label": "ثبت {label}",
        "amount_label": "مبلغ {label}",
        "title_label": "عنوان {label}",
        "category": "دسته‌بندی",
        "date": "تاریخ",
        "description_optional": "توضیحات (اختیاری)",
        "title_required": "عنوان را وارد کن.",
        "category_required": "دسته‌بندی را وارد کن.",
        "amount_positive": "مبلغ باید بیشتر از صفر باشد.",
        "saved_ok": "{label} با موفقیت ثبت شد",
        "save_failed": "ثبت ناموفق بود: {error}",
        "total_income": "جمع درآمد",
        "total_expense": "جمع هزینه",
        "profit": "سود",
        "title": "ConnectAI",
        "subtitle": "دستیار هوشمند کسب‌وکار",
    },
    "en": {
        "contacts_subtitle": "Search and manage your contacts.",
        "search_contact": "🔎 Search contacts",
        "search_placeholder": "Name, phone or email...",
        "contacts_count": "Contacts: {count}",
        "no_contacts_found": "No contacts found yet.",
        "type_work": "💼 Work",
        "type_personal": "👤 Personal",
        "budget_line": "💰 Budget: {budget}",
        "followup_line": "📅 Follow-up: {date}",
        "confirm_delete": "Delete contact \"{name}\"?",
        "yes_delete": "Yes, delete",
        "meeting_created": "Meeting created successfully!",
        "view_meeting": "View meeting in Google Calendar",
        "contact_added": "Contact added successfully!",
        "change_avatar": "Change profile picture",
        "add_income": "Add income",
        "add_expense": "Add expense",
        "finance_report": "Financial report",
        "income": "Income",
        "expense": "Expense",
        "register_label": "Add {label}",
        "amount_label": "{label} amount",
        "title_label": "{label} title",
        "category": "Category",
        "date": "Date",
        "description_optional": "Description (optional)",
        "title_required": "Please enter a title.",
        "category_required": "Please enter a category.",
        "amount_positive": "Amount must be greater than zero.",
        "saved_ok": "{label} saved successfully",
        "save_failed": "Save failed: {error}",
        "total_income": "Total income",
        "total_expense": "Total expenses",
        "profit": "Profit",
        "title": "ConnectAI",
        "subtitle": "AI Business Assistant",
    },
    "es": {
        "contacts_subtitle": "Busca y administra tus contactos.",
        "search_contact": "🔎 Buscar contacto",
        "search_placeholder": "Nombre, teléfono o correo...",
        "contacts_count": "Contactos: {count}",
        "no_contacts_found": "Aún no se encontraron contactos.",
        "type_work": "💼 Trabajo",
        "type_personal": "👤 Personal",
        "budget_line": "💰 Presupuesto: {budget}",
        "followup_line": "📅 Seguimiento: {date}",
        "confirm_delete": "¿Eliminar el contacto «{name}»?",
        "yes_delete": "Sí, eliminar",
        "meeting_created": "¡Reunión creada con éxito!",
        "view_meeting": "Ver reunión en Google Calendar",
        "contact_added": "¡Contacto agregado con éxito!",
        "change_avatar": "Cambiar foto de perfil",
        "add_income": "Registrar ingreso",
        "add_expense": "Registrar gasto",
        "finance_report": "Informe financiero",
        "income": "Ingreso",
        "expense": "Gasto",
        "register_label": "Registrar {label}",
        "amount_label": "Monto de {label}",
        "title_label": "Título de {label}",
        "category": "Categoría",
        "date": "Fecha",
        "description_optional": "Descripción (opcional)",
        "title_required": "Ingresa un título.",
        "category_required": "Ingresa una categoría.",
        "amount_positive": "El monto debe ser mayor que cero.",
        "saved_ok": "{label} registrado con éxito",
        "save_failed": "Error al guardar: {error}",
        "total_income": "Total de ingresos",
        "total_expense": "Total de gastos",
        "profit": "Ganancia",
        "title": "ConnectAI",
        "subtitle": "Asistente inteligente para negocios",
    },
}


def _lang():
    language = st.session_state.get("language", "🇺🇸 English")
    if "فارسی" in language:
        return "fa"
    if "Español" in language:
        return "es"
    return "en"


def nt(key):
    """مثل t() ولی برای کلیدهای جدید"""
    lang = _lang()
    return NEW_TEXTS.get(lang, {}).get(key) or NEW_TEXTS["en"].get(key, key)


def ntf(key, **kwargs):
    """مثل tf() ولی برای کلیدهای جدید (با پارامتر)"""
    return nt(key).format(**kwargs)

def configure_language(current_language=None):
    if current_language in ("fa", "en", "es"):
        return current_language

    return _lang()


def _pretty(text):
    return str(text).replace("_", " ").title()


def t(key):
    value = nt(key)

    if key == "title":
        return value

    return _pretty(value)


def tf(key, **kwargs):
    return ntf(key, **kwargs)