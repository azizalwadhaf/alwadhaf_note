import os
import re
import json
import shutil
import hashlib
import urllib.parse
from datetime import datetime
import flet as ft

def is_strong_password(pwd: str):
    if not isinstance(pwd, str) or len(pwd) < 8:
        return False, "يجب أن تكون كلمة المرور نصاً من 8 خانات على الأقل"
    if not re.search(r"[A-Z]", pwd):
        return False, "يجب أن تحتوي على حرف إنجليزي كبير (A-Z)"
    if not re.search(r"[a-z]", pwd):
        return False, "يجب أن تحتوي على حرف إنجليزي صغير (a-z)"
    if not re.search(r"[0-9]", pwd):
        return False, "يجب أن تحتوي على رقم (0-9)"
    if not re.search(r"[^A-Za-z0-9]", pwd):
        return False, "يجب أن تحتوي على رمز خاص (!@#$%^&*)"
    return True, "كلمة مرور قوية ✅"

def hash_password(pwd: str) -> str:
    return hashlib.sha256(str(pwd).encode("utf-8")).hexdigest()
def main(page: ft.Page):
    page.title = "Abdalaziz Alwadhaf Note 2026"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO, use_material3=True)
    page.padding = 12

    base_dir = os.path.join(os.getcwd(), "AbdalazizNotesData")
    notes_dir = os.path.join(base_dir, "AllNotes")
    trash_dir = os.path.join(base_dir, "Trash")
    folders_dir = os.path.join(base_dir, "Folders")
    os.makedirs(notes_dir, exist_ok=True)
    os.makedirs(trash_dir, exist_ok=True)
    os.makedirs(folders_dir, exist_ok=True)
    meta_file = os.path.join(base_dir, "_meta.json")

    def load_meta():
        if os.path.exists(meta_file):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "pinned": [], "shared": [], "tags": {},
            "auto_save": True, "default_size": 16,
            "lock_enabled": False, "password_hash": ""
        }

    def save_meta():
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    meta = load_meta()
    state = {
        "path": None, "view": "all", "active_folder": notes_dir,
        "locked": False, "focus": False, "font_size": meta.get("default_size", 16),
        "bold": False, "italic": False, "underline": False,
        "color": None, "bg_color": None, "align": ft.TextAlign.RIGHT,
    }

    tag_styles = {
        "عام": {"light_bg": "#FFFFFF", "dark_bg": "#1E1E2E", "border": ft.Colors.OUTLINE, "template": ""},
        "دراسة 🎓": {
            "light_bg": "#F0F7FF", "dark_bg": "#162235", "border": ft.Colors.INDIGO_400,
            "template": f"📚 المادة: \n📅 التاريخ: {datetime.now().strftime('%Y-%m-%d')}\n" + "─" * 18 + "\n• النقاط:\n\n• الملخص:\n"
        },
        "عمل 💼": {
            "light_bg": "#F0FDF9", "dark_bg": "#132A26", "border": ft.Colors.TEAL_500,
            "template": f"💼 المهمة: \n📅 التاريخ: {datetime.now().strftime('%Y-%m-%d')}\n" + "─" * 18 + "\n☐ الأولى:\n☐ الثانية:\n"
        },
        "أفكار 💡": {
            "light_bg": "#FFFBEB", "dark_bg": "#2B2412", "border": ft.Colors.AMBER_600,
            "template": "💡 الفكرة:\n" + "─" * 18 + "\n• التفاصيل:\n• التنفيذ:\n"
        },
        "مهم 🔥": {
            "light_bg": "#FEF2F2", "dark_bg": "#2E1518", "border": ft.Colors.RED_500,
            "template": "🚨 أولوية قصوى:\n" + "─" * 18 + "\n⏰ الموعد:\n• المطلوب:\n"
        },
    }
    def notify(msg):
        page.show_dialog(ft.SnackBar(ft.Text(msg), duration=1800))

    view_badge = ft.Text("📂 كل الملاحظات", size=13, weight=ft.FontWeight.W_600, color=ft.Colors.INDIGO)
    search_field = ft.TextField(hint_text="بحث...", prefix_icon=ft.Icons.SEARCH, border_radius=14, dense=True, expand=True)
    files_dropdown = ft.Dropdown(label="اختر ملاحظة", border_radius=14, expand=True)
    tag_dropdown = ft.Dropdown(
        label="التصنيف", width=130, border_radius=14, value="عام",
        options=[ft.dropdown.Option(t) for t in tag_styles.keys()]
    )

    editor = ft.TextField(
        multiline=True, min_lines=11, expand=True,
        hint_text="ابدأ بكتابة أفكارك وملاحظاتك هنا...",
        border_radius=16, text_align=ft.TextAlign.RIGHT,
        text_style=ft.TextStyle(size=state["font_size"])
    )
    stats_text = ft.Text("الأسطر: 0 | الكلمات: 0 | الحروف: 0 | القراءة: 0 ث", size=12)

    def apply_editor_style():
        editor.text_align = state["align"]
        if state["bg_color"]:
            editor.bgcolor = state["bg_color"]
        editor.text_style = ft.TextStyle(
            size=state["font_size"],
            weight=ft.FontWeight.BOLD if state["bold"] else ft.FontWeight.NORMAL,
            italic=state["italic"],
            decoration=ft.TextDecoration.UNDERLINE if state["underline"] else ft.TextDecoration.NONE,
            color=state["color"],
        )
        page.update()

    def apply_tag_paper(tag_name, insert_template=False):
        style = tag_styles.get(tag_name, tag_styles["عام"])
        is_dark = page.theme_mode == ft.ThemeMode.DARK
        if not state["bg_color"]:
            editor.bgcolor = style["dark_bg"] if is_dark else style["light_bg"]
        editor.border_color = style["border"]
        editor.focused_border_color = style["border"]
        if insert_template and style["template"]:
            editor.value = style["template"] if not (editor.value or "").strip() else (editor.value or "") + "\n\n" + style["template"]
            update_stats()
        page.update()
    def get_all_active_files():
        items = [(f, os.path.join(notes_dir, f), "عام") for f in os.listdir(notes_dir) if f.endswith(".txt")]
        for folder in os.listdir(folders_dir):
            fp = os.path.join(folders_dir, folder)
            if os.path.isdir(fp):
                items.extend([(f, os.path.join(fp, f), folder) for f in os.listdir(fp) if f.endswith(".txt")])
        return items

    def refresh_files(query=""):
        q = (query or "").strip().lower()
        if state["view"] == "trash":
            files = [(f, os.path.join(trash_dir, f), "سلة المحذوفات") for f in os.listdir(trash_dir) if f.endswith(".txt")]
        elif state["view"] == "shared":
            files = [item for item in get_all_active_files() if item[0] in meta["shared"]]
        elif state["view"] == "folder":
            fp = state["active_folder"]
            files = [(f, os.path.join(fp, f), os.path.basename(fp)) for f in os.listdir(fp) if f.endswith(".txt")]
        else:
            files = get_all_active_files()

        files.sort(key=lambda x: (0 if x[0] in meta["pinned"] else 1, x[0]))
        files_dropdown.options = [
            ft.dropdown.Option(key=fp, text=f"{'📌 ' if fn in meta['pinned'] else ''}{fn} [{meta['tags'].get(fn, 'عام')} - {loc}]")
            for fn, fp, loc in files if not q or q in fn.lower()
        ]
        update_drawer_counts()
        page.update()

    search_field.on_change = lambda e: refresh_files(search_field.value)

    def update_stats(e=None):
        txt = editor.value or ""
        lines = len(txt.splitlines()) if txt else 0
        words = len(txt.split())
        read_sec = max(1, round((words / 200) * 60)) if words > 0 else 0
        stats_text.value = f"الأسطر: {lines} | الكلمات: {words} | الحروف: {len(txt)} | القراءة: ~{read_sec} ث"
        if meta.get("auto_save") and state["path"] and not state["locked"] and state["view"] != "trash":
            try:
                with open(state["path"], "w", encoding="utf-8") as f:
                    f.write(txt)
            except Exception:
                pass
        page.update()

    editor.on_change = update_stats
    def load_selected(e):
        path = files_dropdown.value
        if not path or not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            editor.value = f.read()
        state["path"] = path
        fname = os.path.basename(path)
        state["locked"] = (state["view"] == "trash") or (not os.access(path, os.W_OK))
        editor.read_only = state["locked"]
        tag_dropdown.value = meta["tags"].get(fname, "عام")
        apply_tag_paper(tag_dropdown.value, False)
        update_stats()
        notify(f"تم فتح: {fname}")

    files_dropdown.on_select = load_selected

    def on_tag_change(e):
        tag_name = tag_dropdown.value
        apply_tag_paper(tag_name, not (editor.value or "").strip())
        if state["path"]:
            meta["tags"][os.path.basename(state["path"])] = tag_name
            save_meta()
            refresh_files(search_field.value)

    tag_dropdown.on_select = on_tag_change

    def save_note(e):
        if state["locked"]:
            notify("الملاحظة للقراءة فقط 🔒")
            return
        if not state["path"]:
            open_new_dialog(None)
            return
        with open(state["path"], "w", encoding="utf-8") as f:
            f.write(editor.value or "")
        notify("تم الحفظ بنجاح ✅")

    def open_new_dialog(e):
        name_input = ft.TextField(label="اسم الملاحظة الجديدة", border_radius=12)
        def create_confirm(ev):
            name = (name_input.value or "").strip()
            if name:
                if not name.endswith(".txt"):
                    name += ".txt"
                target = state["active_folder"] if state["view"] == "folder" else notes_dir
                path = os.path.join(target, name)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(editor.value or "")
                state["path"], state["locked"], editor.read_only = path, False, False
                meta["tags"][name] = tag_dropdown.value or "عام"
                save_meta()
                refresh_files(search_field.value)
                files_dropdown.value = path
                notify(f"تم إنشاء: {name}")
            page.pop_dialog()
        page.show_dialog(ft.AlertDialog(title=ft.Text("ملاحظة جديدة"), content=name_input, actions=[ft.TextButton("إلغاء", on_click=lambda ev: page.pop_dialog()), ft.Button("إنشاء", on_click=create_confirm)]))

    def delete_or_restore_note(e):
        if not state["path"] or not os.path.exists(state["path"]):
            return
        fname = os.path.basename(state["path"])
        if state["view"] == "trash":
            os.remove(state["path"])
            notify("تم الحذف النهائي 🗑️")
        else:
            shutil.move(state["path"], os.path.join(trash_dir, fname))
            notify("نُقلت لسلة المحذوفات ♻️")
        state["path"], editor.value, files_dropdown.value = None, "", None
        refresh_files(search_field.value)
        update_stats()

    def restore_from_trash(e):
        if state["view"] == "trash" and state["path"] and os.path.exists(state["path"]):
            shutil.move(state["path"], os.path.join(notes_dir, os.path.basename(state["path"])))
            state["path"], editor.value = None, ""
            refresh_files(search_field.value)
            notify("تمت الاستعادة بنجاح ✅")
    def lock_app(e=None):
        if not meta.get("lock_enabled") or not meta.get("password_hash"):
            notify("فعّل كلمة المرور أولاً من الإعدادات ⚙️")
            return
        pwd_entry = ft.TextField(label="أدخل كلمة المرور", password=True, can_reveal_password=True, border_radius=12, autofocus=True)
        err_lbl = ft.Text("", color=ft.Colors.RED_600, size=12)

        def unlock_attempt(ev=None):
            if hash_password(str(pwd_entry.value or "")) == meta.get("password_hash"):
                page.pop_dialog()
                notify("تم فتح القفل بنجاح 🔓")
            else:
                err_lbl.value = "كلمة المرور غير صحيحة ❌"
                page.update()

        pwd_entry.on_submit = unlock_attempt
        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row([ft.Icon(ft.Icons.LOCK, color=ft.Colors.INDIGO), ft.Text("التطبيق محمي بكلمة مرور")]),
            content=ft.Column([ft.Text("Abdalaziz Alwadhaf Note 2026", weight=ft.FontWeight.BOLD), pwd_entry, err_lbl], tight=True, spacing=8),
            actions=[ft.Button("فتح التطبيق", icon=ft.Icons.LOCK_OPEN, on_click=unlock_attempt)],
        ))

    def open_settings_and_about(e):
        page.close_drawer()
        auto_sw = ft.Switch(label="الحفظ التلقائي أثناء الكتابة", value=meta.get("auto_save", True))
        dark_sw = ft.Switch(label="الوضع الليلي (Dark Mode)", value=(page.theme_mode == ft.ThemeMode.DARK))
        lock_sw = ft.Switch(label="تفعيل قفل التطبيق بكلمة مرور قوية", value=meta.get("lock_enabled", False))
        new_pwd_field = ft.TextField(label="كلمة المرور القوية (حروف + أرقام + رموز)", password=True, can_reveal_password=True, border_radius=12, hint_text="مثال: Aziz@2026")
        pwd_hint_txt = ft.Text("مفعّلة حالياً" if meta.get("password_hash") else "غير معيّنة بعد", size=11, color=ft.Colors.GREY_600)

        def save_settings(ev):
            new_pwd = str(new_pwd_field.value or "")
            if lock_sw.value:
                if new_pwd:
                    ok, msg = is_strong_password(new_pwd)
                    if not ok:
                        pwd_hint_txt.value, pwd_hint_txt.color = msg, ft.Colors.RED_600
                        page.update()
                        return
                    meta["password_hash"] = hash_password(new_pwd)
                elif not meta.get("password_hash"):
                    pwd_hint_txt.value, pwd_hint_txt.color = "اكتب كلمة مرور قوية أولاً!", ft.Colors.RED_600
                    page.update()
                    return
            meta["lock_enabled"], meta["auto_save"] = lock_sw.value, auto_sw.value
            save_meta()
            page.theme_mode = ft.ThemeMode.DARK if dark_sw.value else ft.ThemeMode.LIGHT
            apply_tag_paper(tag_dropdown.value, False)
            page.pop_dialog()
            notify("تم حفظ الإعدادات والحماية ✅")
        dev_card = ft.Container(
            padding=12, border_radius=14, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=ft.Column([
                ft.Text("👨‍💻 حول البرنامج والمطور", weight=ft.FontWeight.BOLD, size=15),
                ft.Text("التطبيق: Abdalaziz Alwadhaf Note (2026)"),
                ft.Text("المطور: عبدالعزيز يحيى علي الوظاف"),
                ft.Text("التخصص: تقنية معلومات - جامعة صنعاء"),
                ft.Text("للتواصل والدعم: +967772111370"),
                ft.Button("مراسلة المطور عبر واتساب", icon=ft.Icons.CHAT, on_click=lambda ev: page.launch_url("https://wa.me/967772111370")),
            ], spacing=5)
        )

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("⚙️ الإعدادات وحول التطبيق"),
            content=ft.Column([auto_sw, dark_sw, ft.Divider(), ft.Text("🛡️ الحماية", weight=ft.FontWeight.BOLD), lock_sw, new_pwd_field, pwd_hint_txt, ft.Divider(), dev_card], tight=True, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton("إغلاق", on_click=lambda ev: page.pop_dialog()), ft.Button("حفظ", on_click=save_settings)]
        ))

    def open_folders_manager(e):
        page.close_drawer()
        folder_input = ft.TextField(label="اسم المجلد الجديد", border_radius=12)
        def create_folder(ev):
            fn = (folder_input.value or "").strip()
            if fn:
                fp = os.path.join(folders_dir, fn)
                os.makedirs(fp, exist_ok=True)
                state.update({"view": "folder", "active_folder": fp})
                view_badge.value = f"📁 مجلد: {fn}"
                refresh_files()
                page.pop_dialog()
                notify(f"تم فتح مجلد: {fn}")

        btns = [
            ft.OutlinedButton(f"📁 {d}", on_click=lambda ev, p=os.path.join(folders_dir, d), n=d: (state.update({"view": "folder", "active_folder": p}), setattr(view_badge, "value", f"📁 مجلد: {n}"), refresh_files(), page.pop_dialog()))
            for d in os.listdir(folders_dir) if os.path.isdir(os.path.join(folders_dir, d))
        ]
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("🗂️ إدارة المجلدات"),
            content=ft.Column([folder_input, ft.Button("إنشاء مجلد", icon=ft.Icons.CREATE_NEW_FOLDER, on_click=create_folder), ft.Divider(), ft.Row(btns, wrap=True) if btns else ft.Text("لا توجد مجلدات")], tight=True, spacing=10),
            actions=[ft.TextButton("إغلاق", on_click=lambda ev: page.pop_dialog())]
        ))
    count_all_txt = ft.Text("0", color=ft.Colors.GREY_600)
    count_folders_txt = ft.Text("0", color=ft.Colors.GREY_600)

    def update_drawer_counts():
        count_all_txt.value = str(len(get_all_active_files()))
        count_folders_txt.value = str(len([d for d in os.listdir(folders_dir) if os.path.isdir(os.path.join(folders_dir, d))]))

    def switch_view(v, label):
        state["view"], state["active_folder"], view_badge.value = v, notes_dir, label
        restore_btn.visible = (v == "trash")
        page.close_drawer()
        refresh_files(search_field.value)

    page.drawer = ft.NavigationDrawer(controls=[
        ft.Container(padding=ft.Padding(16, 20, 16, 8), content=ft.Row([ft.IconButton(ft.Icons.SETTINGS_OUTLINED, icon_size=26, on_click=open_settings_and_about), ft.Text("Abdalaziz Note", weight=ft.FontWeight.BOLD, size=16)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)),
        ft.ListTile(leading=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED), title=ft.Text("كل الملاحظات", weight=ft.FontWeight.BOLD), trailing=count_all_txt, on_click=lambda e: switch_view("all", "📂 كل الملاحظات")),
        ft.ListTile(leading=ft.Icon(ft.Icons.PEOPLE_OUTLINE), title=ft.Row([ft.Text("الملاحظات التي تمت مشاركتها"), ft.Container(content=ft.Text("BETA", size=9, color=ft.Colors.WHITE), bgcolor=ft.Colors.GREY_600, padding=3, border_radius=4)]), on_click=lambda e: switch_view("shared", "🤝 الملاحظات التي تمت مشاركتها")),
        ft.ListTile(leading=ft.Icon(ft.Icons.DELETE_OUTLINE), title=ft.Text("سلة المحذوفات"), on_click=lambda e: switch_view("trash", "🗑️ سلة المحذوفات")),
        ft.Divider(),
        ft.ListTile(leading=ft.Icon(ft.Icons.FOLDER_OUTLINED), title=ft.Text("المجلدات"), trailing=count_folders_txt, on_click=open_folders_manager),
        ft.Container(padding=16, content=ft.FilledTonalButton("إدارة المجلدات", on_click=open_folders_manager, expand=True)),
    ])

    def share_note_dialog(e):
        content = (editor.value or "").strip()
        if not content:
            notify("اكتب نصاً أولاً للمشاركة")
            return
        if state["path"] and os.path.basename(state["path"]) not in meta["shared"]:
            meta["shared"].append(os.path.basename(state["path"]))
            save_meta()
        encoded = urllib.parse.quote(content)
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("📤 مشاركة الملاحظة"),
            content=ft.Column([
                ft.Button("واتساب", icon=ft.Icons.CHAT, on_click=lambda ev: page.launch_url(f"https://wa.me/?text={encoded}")),
                ft.Button("تيليجرام", icon=ft.Icons.SEND, on_click=lambda ev: page.launch_url(f"https://t.me/share/url?text={encoded}")),
                ft.OutlinedButton("نسخ النص", icon=ft.Icons.COPY, on_click=lambda ev: (page.set_clipboard(content), page.pop_dialog(), notify("تم النسخ 📋"))),
            ], tight=True, spacing=8),
            actions=[ft.TextButton("إغلاق", on_click=lambda ev: page.pop_dialog())]
        ))

    def select_all_text(e):
        if editor.value:
            editor.selection = ft.TextSelection(base_offset=0, extent_offset=len(editor.value))
            editor.focus()
            page.update()    
    def pick_color_dialog(is_bg=False):
        colors_map = [("تلقائي", None), ("أحمر", ft.Colors.RED_600), ("أزرق", ft.Colors.INDIGO_600), ("أخضر", ft.Colors.TEAL_600), ("أصفر", ft.Colors.AMBER_200 if is_bg else ft.Colors.AMBER_800)]
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("لون التمييز" if is_bg else "لون النص"),
            content=ft.Row([ft.OutlinedButton(n, on_click=lambda ev, c=col: (state.update({"bg_color": c} if is_bg else {"color": c}), apply_editor_style(), page.pop_dialog())) for n, col in colors_map], wrap=True)
        ))

    restore_btn = ft.Button("♻️ استعادة", visible=False, on_click=restore_from_trash)

    top_controls = ft.Column([
        ft.Row([
            ft.Button("جديد", icon=ft.Icons.ADD, on_click=open_new_dialog),
            ft.Button("حفظ", icon=ft.Icons.SAVE, on_click=save_note),
            ft.OutlinedButton("حذف", icon=ft.Icons.DELETE_OUTLINE, on_click=delete_or_restore_note),
            restore_btn,
            ft.OutlinedButton("📤 مشاركة", on_click=share_note_dialog),
            ft.OutlinedButton("تحديد الكل", on_click=select_all_text),
            ft.IconButton(ft.Icons.PUSH_PIN_OUTLINED, on_click=lambda e: (meta["pinned"].insert(0, os.path.basename(state["path"])) if state["path"] and os.path.basename(state["path"]) not in meta["pinned"] else None, save_meta(), refresh_files(), notify("تم التثبيت 📌"))),
            ft.IconButton(ft.Icons.LOCK_OUTLINE, on_click=lambda e: (state.update({"locked": not state["locked"]}), setattr(editor, "read_only", state["locked"]), page.update(), notify("تم قفل/فك قفل الملاحظة 🔒")) if state["path"] else None),
        ], wrap=True),
        ft.Row([view_badge, search_field]),
        ft.Row([files_dropdown, tag_dropdown]),
    ], spacing=8)

    bottom_format_bar = ft.Container(
        padding=6, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        content=ft.Row([
            ft.OutlinedButton("B", on_click=lambda e: (state.update({"bold": not state["bold"]}), apply_editor_style())),
            ft.OutlinedButton("I", on_click=lambda e: (state.update({"italic": not state["italic"]}), apply_editor_style())),
            ft.OutlinedButton("U", on_click=lambda e: (state.update({"underline": not state["underline"]}), apply_editor_style())),
            ft.OutlinedButton("A+", on_click=lambda e: (state.update({"font_size": min(32, state["font_size"] + 2)}), apply_editor_style())),
            ft.OutlinedButton("A-", on_click=lambda e: (state.update({"font_size": max(12, state["font_size"] - 2)}), apply_editor_style())),
            ft.OutlinedButton("🎨", on_click=lambda e: pick_color_dialog(False)),
            ft.OutlinedButton("🅰", on_click=lambda e: pick_color_dialog(True)),
            ft.OutlinedButton("⇒", on_click=lambda e: (state.update({"align": ft.TextAlign.RIGHT}), apply_editor_style())),
            ft.OutlinedButton("⇔", on_click=lambda e: (state.update({"align": ft.TextAlign.CENTER}), apply_editor_style())),
            ft.OutlinedButton("⇐", on_click=lambda e: (state.update({"align": ft.TextAlign.LEFT}), apply_editor_style())),
            ft.OutlinedButton("📄 قالب", on_click=lambda e: apply_tag_paper(tag_dropdown.value, True)),
            ft.OutlinedButton("☑️", on_click=lambda e: (setattr(editor, "value", (editor.value or "") + "\n☐ "), update_stats())),
            ft.OutlinedButton("●", on_click=lambda e: (setattr(editor, "value", (editor.value or "") + "\n• "), update_stats())),
        ], scroll=ft.ScrollMode.AUTO, spacing=5)
    )

    header = ft.Row([
        ft.IconButton(ft.Icons.MENU, icon_size=26, on_click=lambda e: page.open_drawer()),
        ft.Text("Abdalaziz Alwadhaf Note", size=18, weight=ft.FontWeight.BOLD, expand=True),
        ft.IconButton(ft.Icons.SHIELD_OUTLINED, on_click=lock_app, tooltip="قفل التطبيق"),
        ft.IconButton(ft.Icons.SETTINGS_OUTLINED, on_click=open_settings_and_about, tooltip="الإعدادات"),
        ft.IconButton(ft.Icons.CENTER_FOCUS_STRONG, on_click=lambda e: (state.update({"focus": not state["focus"]}), setattr(top_controls, "visible", not state["focus"]), setattr(bottom_format_bar, "visible", not state["focus"]), page.update()), tooltip="وضع التركيز"),
    ])

    page.add(header, top_controls, editor, bottom_format_bar, ft.Container(content=stats_text, padding=8, border_radius=10, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST))
    refresh_files()
    if meta.get("lock_enabled") and meta.get("password_hash"):
        lock_app()

ft.run(main)