from __future__ import annotations

from typing import Any

from nicegui import ui

from bank_service import BankError, BankService, MAX_DEPOSIT_AMOUNT

service = BankService()

NAV_ITEMS = [
    ("dashboard", "Dashboard", "dashboard"),
    ("create", "Open Account", "person_add"),
    ("deposit", "Deposit Funds", "south_west"),
    ("withdraw", "Withdraw Funds", "north_east"),
    ("details", "Account Details", "badge"),
    ("update", "Update Profile", "manage_accounts"),
    ("delete", "Close Account", "delete_forever"),
]


def format_currency(amount: int | float) -> str:
    return f"${int(amount):,}"


def inject_styles() -> None:
    ui.add_head_html(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
            body {
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                background-color: #f8fafc;
            }
            body.body--dark {
                background-color: #0b1120;
            }
            .tabular-nums {
                font-variant-numeric: tabular-nums;
            }
            .bank-card-gradient {
                background: linear-gradient(135deg, #1e3a8a 0%, #1d4ed8 48%, #0f766e 100%);
            }
            .glass-card {
                border: 1px solid rgba(148, 163, 184, 0.22);
                box-shadow: 0 4px 20px -4px rgba(15, 23, 42, 0.06);
                border-radius: 16px;
            }
            body.body--dark .glass-card {
                background-color: #111827;
                border: 1px solid rgba(148, 163, 184, 0.16);
                box-shadow: 0 8px 24px -6px rgba(0, 0, 0, 0.45);
            }

            /* ───────── Theme variables ───────── */
            :root {
                --fx-ripple: 37, 99, 235;      /* RGB of the water ripple (blue) */
                --fx-glow: 37, 99, 235;        /* RGB of the hover glow */
            }
            body.body--dark {
                --fx-ripple: 255, 105, 180;    /* pink ripple in dark mode */
                --fx-glow: 96, 165, 250;
            }

            /* ───────── Header + sidebar follow the dark theme ───────── */
            body.body--dark .q-header {
                background-color: #0f172a !important;
                color: #f1f5f9 !important;
                border-bottom: 1px solid rgba(148, 163, 184, 0.16) !important;
            }
            body.body--dark .q-drawer,
            body.body--dark .q-drawer__content,
            body.body--dark .q-drawer .q-scrollarea {
                background-color: #0f172a !important;
                color: #e2e8f0;
                border-color: rgba(148, 163, 184, 0.16) !important;
            }
            body.body--dark .q-header .text-slate-500 { color: #94a3b8 !important; }
            .q-header .text-xs { font-size: 0.8rem; }

            /* ───────── Glossy water-wave hover on buttons ───────── */
            :root {
                --wave-a: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='10' viewBox='0 0 80 10'%3E%3Cpath d='M0 5 Q20 -2 40 5 T80 5 V10 H0Z' fill='white' fill-opacity='0.32'/%3E%3C/svg%3E");
                --wave-b: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='50' height='10' viewBox='0 0 50 10'%3E%3Cpath d='M0 5 Q12.5 10 25 5 T50 5 V10 H0Z' fill='white' fill-opacity='0.22'/%3E%3C/svg%3E");
                --wave-fill: rgba(255, 255, 255, 0.26);
            }
            /* flat / outline buttons are transparent, so use a tinted wave */
            .q-btn--flat, .q-btn--outline {
                --wave-a: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='10' viewBox='0 0 80 10'%3E%3Cpath d='M0 5 Q20 -2 40 5 T80 5 V10 H0Z' fill='%232563eb' fill-opacity='0.22'/%3E%3C/svg%3E");
                --wave-b: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='50' height='10' viewBox='0 0 50 10'%3E%3Cpath d='M0 5 Q12.5 10 25 5 T50 5 V10 H0Z' fill='%232563eb' fill-opacity='0.14'/%3E%3C/svg%3E");
                --wave-fill: rgba(37, 99, 235, 0.16);
            }
            body.body--dark .q-btn--flat, body.body--dark .q-btn--outline {
                --wave-a: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='10' viewBox='0 0 80 10'%3E%3Cpath d='M0 5 Q20 -2 40 5 T80 5 V10 H0Z' fill='%23ff69b4' fill-opacity='0.28'/%3E%3C/svg%3E");
                --wave-b: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='50' height='10' viewBox='0 0 50 10'%3E%3Cpath d='M0 5 Q12.5 10 25 5 T50 5 V10 H0Z' fill='%23ff69b4' fill-opacity='0.18'/%3E%3C/svg%3E");
                --wave-fill: rgba(255, 105, 180, 0.20);
            }

            .q-btn {
                overflow: hidden;
                isolation: isolate;
                transition: transform 0.25s ease, box-shadow 0.25s ease;
                /* gloss sweep layer (moves across the button on hover) */
                background-image: linear-gradient(115deg, transparent 35%, rgba(255,255,255,0.38) 50%, transparent 65%);
                background-size: 260% 100%;
                background-position: 160% 0;
                background-repeat: no-repeat;
            }
            .q-btn__content { position: relative; z-index: 2; }

            /* the rising wave */
            .q-btn::after {
                content: "";
                position: absolute;
                left: 0; right: 0; top: -9px;
                height: calc(100% + 9px);
                z-index: 1;
                pointer-events: none;
                background-image: var(--wave-a), var(--wave-b), linear-gradient(var(--wave-fill), var(--wave-fill));
                background-size: 80px 10px, 50px 10px, 100% 100%;
                background-position: 0 0, 0 4px, 0 9px;
                background-repeat: repeat-x, repeat-x, no-repeat;
                transform: translateY(calc(100% + 12px));
                transition: transform 0.7s cubic-bezier(.22, .8, .3, 1);
                animation: wave-move 2.2s linear infinite;
            }
            @keyframes wave-move {
                to { background-position: 80px 0, -50px 4px, 0 9px; }
            }
            .q-btn:not(.disabled):hover {
                transform: translateY(-1px);
                box-shadow: 0 8px 20px -6px rgba(var(--fx-glow), 0.5);
                animation: gloss-sweep 0.9s ease forwards;
            }
            .q-btn:not(.disabled):hover::after { transform: translateY(0); }
            @keyframes gloss-sweep {
                from { background-position: 160% 0; }
                to   { background-position: -60% 0; }
            }
            .q-btn:not(.disabled):active { transform: translateY(0) scale(0.97); box-shadow: none; }
            .q-btn.q-btn--round:hover { box-shadow: none; }

            /* Outline buttons: readable text + soft tinted fill */
            .q-btn.q-btn--outline.text-secondary { background: rgba(15, 118, 110, 0.08); }
            .q-btn.q-btn--outline.text-primary   { background: rgba(29, 78, 216, 0.08); }
            body.body--dark .q-btn.q-btn--outline.text-secondary {
                color: #5eead4 !important; background: rgba(45, 212, 191, 0.10);
            }
            body.body--dark .q-btn.q-btn--outline.text-primary {
                color: #93c5fd !important; background: rgba(96, 165, 250, 0.12);
            }

            /* ───────── Cards and table rows ───────── */
            .glass-card { transition: transform 0.2s ease, box-shadow 0.2s ease; }
            .glass-card:hover { box-shadow: 0 10px 28px -8px rgba(var(--fx-glow), 0.28); }
            .q-table tbody tr { transition: background-color 0.2s ease; }
            .q-table tbody tr:hover { background-color: rgba(var(--fx-glow), 0.08); }
            body.body--dark .q-table thead tr { background-color: rgba(148, 163, 184, 0.08); }

            /* ───────── Water ripple on click ───────── */
            .water-ripple {
                position: fixed;
                width: 220px; height: 220px;
                border-radius: 50%;
                pointer-events: none;
                z-index: 99999;
                border: 2px solid rgba(var(--fx-ripple), 0.85);
                background: radial-gradient(circle, rgba(var(--fx-ripple), 0.30) 0%, rgba(var(--fx-ripple), 0.08) 70%, transparent 100%);
                transform: translate(-50%, -50%) scale(0);
                animation: water-ripple 0.85s ease-out forwards;
            }
            .water-ripple.second { animation-delay: 0.12s; opacity: 0.7; }
            @keyframes water-ripple {
                to { transform: translate(-50%, -50%) scale(1); opacity: 0; }
            }
        </style>
        <script>
            document.addEventListener('click', function (e) {
                if (!e.target.closest('.q-btn')) return;
                ['', 'second'].forEach(function (extra) {
                    var r = document.createElement('span');
                    r.className = 'water-ripple ' + extra;
                    r.style.left = e.clientX + 'px';
                    r.style.top = e.clientY + 'px';
                    document.body.appendChild(r);
                    setTimeout(function () { r.remove(); }, 1100);
                });
            }, true);
        </script>
        """
    )


def main_page() -> None:
    ui.colors(
        primary="#1d4ed8",
        secondary="#0f766e",
        accent="#4f46e5",
        positive="#16a34a",
        negative="#dc2626",
        warning="#d97706",
        info="#0284c7",
    )
    inject_styles()
    dark = ui.dark_mode(value=False)
    page_client = ui.context.client

    state: dict[str, Any] = {
        "view": "dashboard",
        "account_no": "",
        "pin": "",
        "account": None,
        "search": "",
        "selected_row_acc": "",
    }

    nav_buttons: dict[str, ui.button] = {}
    panels: dict[str, ui.column] = {}

    def notify_ok(message: str) -> None:
        with page_client:
            ui.notify(message, type="positive", position="top-right", timeout=3500)

    def notify_err(message: str) -> None:
        with page_client:
            ui.notify(message, type="negative", position="top-right", timeout=4500)

    def copy_text(value: str, label: str = "Copied") -> None:
        if not value:
            return
        with page_client:
            ui.clipboard.write(value)
        notify_ok(f"{label}: {value}")

    def sync_credential_inputs() -> None:
        acc_no = state["account_no"]
        pin_val = state["pin"]
        for inp in credential_acc_inputs:
            inp.value = acc_no
        for inp in credential_pin_inputs:
            inp.value = pin_val

    def set_active_session(account: dict[str, Any], pin: Any) -> None:
        state["account"] = dict(account)
        state["account_no"] = str(account["accountNo."])
        state["pin"] = "" if pin is None else str(pin).strip()
        sync_credential_inputs()
        refresh_all()

    def clear_active_session() -> None:
        state["account"] = None
        state["account_no"] = ""
        state["pin"] = ""
        dep_feedback.clear()
        wd_feedback.clear()
        created_result_box.clear()
        sync_credential_inputs()
        refresh_all()
        notify_ok("Signed out of active account.")

    def reload_active_account_if_any() -> None:
        if state["account_no"] and state["pin"]:
            try:
                state["account"] = service.authenticate(state["account_no"], state["pin"])
            except BankError:
                state["account"] = None

    def switch_view(target: str) -> None:
        state["view"] = target
        for key, panel in panels.items():
            panel.set_visibility(key == target)
        for key, btn in nav_buttons.items():
            if key == target:
                btn.props("unelevated color=primary text-color=white")
            else:
                btn.props("flat color=grey-7")
        if target == "update":
            prefill_update_placeholders()

    # ── Top Header ──────────────────────────────────────────────────────────
    with ui.header(elevated=False).classes(
        "bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 "
        "border-b border-slate-200 dark:border-slate-800 px-4 py-2.5 items-center justify-between"
    ):
        with ui.row().classes("items-center gap-3"):
            menu_btn = ui.button(icon="menu").props("flat round dense")
            with ui.row().classes("items-center gap-2.5"):
                with ui.element("div").classes(
                    "w-9 h-9 rounded-xl bg-blue-700 text-white flex items-center justify-center shadow-sm"
                ):
                    ui.icon("account_balance", size="20px")
                with ui.column().classes("gap-0 leading-tight"):
                    ui.label("VaultCore Bank").classes("text-base font-bold tracking-tight")
                    ui.label("Account & Ledger Management").classes(
                        "text-xs text-slate-500 dark:text-slate-400"
                    )

        with ui.row().classes("items-center gap-3"):
            session_badge_container = ui.row().classes("items-center gap-2")

            with ui.dialog() as signin_dlg, ui.card().classes("w-96 p-6 glass-card"):
                ui.label("Sign In to Account").classes("text-lg font-bold mb-1")
                ui.label("Verify your Account No. and 4-digit PIN to auto-fill operations.").classes(
                    "text-xs text-slate-500 mb-4"
                )
                signin_acc_in = ui.input("Account No.").props("outlined dense").classes("w-full")
                signin_pin_in = ui.input(
                    "4-Digit PIN",
                    password=True,
                    password_toggle_button=True,
                ).props("outlined dense maxlength=4").classes("w-full")

                def submit_login() -> None:
                    try:
                        acc = service.authenticate(signin_acc_in.value, signin_pin_in.value)
                    except BankError as exc:
                        notify_err(str(exc))
                        return
                    set_active_session(acc, signin_pin_in.value)
                    signin_dlg.close()
                    notify_ok(f"Signed in as {acc['name']} ({acc['accountNo.']}).")

                signin_pin_in.on("keydown.enter", submit_login)

                with ui.row().classes("w-full justify-end gap-2 mt-4"):
                    ui.button("Cancel", on_click=signin_dlg.close).props("flat")
                    ui.button("Sign In", icon="login", on_click=submit_login).props(
                        "unelevated color=primary"
                    ).mark("signin-submit")

            def open_signin_dialog(prefill_acc: str = "") -> None:
                signin_acc_in.value = prefill_acc or state["account_no"]
                signin_pin_in.value = state["pin"]
                signin_dlg.open()

            dark_btn = ui.button(icon="dark_mode").props("flat round dense").tooltip("Toggle Dark Mode")

            def toggle_dark() -> None:
                dark.toggle()
                dark_btn.props(f"icon={'light_mode' if dark.value else 'dark_mode'}")

            dark_btn.on_click(toggle_dark)

    # ── Left Navigation Drawer ──────────────────────────────────────────────
    with ui.left_drawer(value=True, bordered=True).classes(
        "bg-white dark:bg-slate-900 p-4 flex flex-col justify-between"
    ) as drawer:
        menu_btn.on_click(drawer.toggle)

        with ui.column().classes("w-full gap-1.5"):
            ui.label("BANKING SERVICES").classes(
                "text-[11px] font-semibold tracking-wider text-slate-400 px-3 mb-1"
            )
            for key, label, icon in NAV_ITEMS:
                btn = (
                    ui.button(label, icon=icon, on_click=lambda k=key: switch_view(k))
                    .classes("w-full justify-start rounded-xl px-3 py-2 text-sm font-medium")
                    .props("no-caps")
                )
                nav_buttons[key] = btn

        with ui.card().classes("w-full p-3.5 glass-card bg-slate-50 dark:bg-slate-800/60 mt-4"):
            ui.label("Quick Session").classes("text-xs font-semibold text-slate-500 uppercase tracking-wide")
            sidebar_session_col = ui.column().classes("w-full gap-2 mt-2")

    # Track credential inputs across Deposit / Withdraw / Details / Update / Delete
    credential_acc_inputs: list[ui.input] = []
    credential_pin_inputs: list[ui.input] = []

    def credential_pair(parent_col: ui.column) -> tuple[ui.input, ui.input]:
        with parent_col:
            with ui.row().classes("w-full gap-3 flex-wrap"):
                acc_in = (
                    ui.input("Account Number", placeholder="e.g. &9et78", value=state["account_no"])
                    .props("outlined dense clearable")
                    .classes("flex-1 min-w-[200px]")
                )
                pin_in = (
                    ui.input(
                        "4-Digit PIN",
                        placeholder="XXXX",
                        value=state["pin"],
                        password=True,
                        password_toggle_button=True,
                    )
                    .props("outlined dense maxlength=4")
                    .classes("w-44")
                )
                credential_acc_inputs.append(acc_in)
                credential_pin_inputs.append(pin_in)
        return acc_in, pin_in

    # ── Main Content Container ──────────────────────────────────────────────
    with ui.column().classes("w-full max-w-6xl mx-auto p-4 md:p-6 gap-6"):

        # ── 1. DASHBOARD VIEW ───────────────────────────────────────────────
        dash_panel = ui.column().classes("w-full gap-6")
        panels["dashboard"] = dash_panel

        with dash_panel:
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                with ui.column().classes("gap-0.5"):
                    ui.label("Bank Overview").classes("text-2xl font-bold tracking-tight")
                    ui.label("Real-time view of accounts, reserves, and quick banking actions.").classes(
                        "text-sm text-slate-500 dark:text-slate-400"
                    )
                with ui.row().classes("gap-2"):
                    ui.button("New Account", icon="person_add", on_click=lambda: switch_view("create")).props(
                        "unelevated color=primary no-caps"
                    ).classes("rounded-xl")
                    ui.button("Deposit", icon="south_west", on_click=lambda: switch_view("deposit")).props(
                        "outline color=secondary no-caps"
                    ).classes("rounded-xl")
                    ui.button("Withdraw", icon="north_east", on_click=lambda: switch_view("withdraw")).props(
                        "outline color=primary no-caps"
                    ).classes("rounded-xl")

            # KPI Cards
            kpi_row = ui.row().classes("w-full grid grid-cols-1 sm:grid-cols-3 gap-4")

            # Accounts Directory Card
            with ui.card().classes("w-full p-5 glass-card gap-4"):
                with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                    with ui.column().classes("gap-0"):
                        ui.label("Accounts Directory").classes("text-lg font-bold")
                        ui.label(
                            "Select a row to copy its Account No. or sign in with PIN. PINs are never displayed."
                        ).classes("text-xs text-slate-500 dark:text-slate-400")
                    with ui.row().classes("items-center gap-2"):
                        search_input = (
                            ui.input(placeholder="Search name, email, or account...")
                            .props("outlined dense clearable")
                            .classes("w-64")
                        )
                        ui.button(icon="refresh", on_click=lambda: refresh_all()).props(
                            "flat round dense"
                        ).tooltip("Reload data.json")

                columns = [
                    {"name": "accountNo", "label": "Account No.", "field": "accountNo", "align": "left", "sortable": True},
                    {"name": "name", "label": "Account Holder", "field": "name", "align": "left", "sortable": True},
                    {"name": "email", "label": "Email", "field": "email", "align": "left", "sortable": True},
                    {"name": "phone", "label": "Phone", "field": "phone", "align": "left"},
                    {"name": "age", "label": "Age", "field": "age", "align": "center", "sortable": True},
                    {"name": "balance", "label": "Balance", "field": "balance", "align": "right", "sortable": True},
                ]

                selected_bar = ui.row().classes(
                    "w-full items-center justify-between bg-blue-50 dark:bg-blue-950/40 "
                    "border border-blue-200 dark:border-blue-900 rounded-xl px-4 py-2.5"
                )
                selected_bar.set_visibility(False)
                with selected_bar:
                    selected_label = ui.label("").classes("text-sm font-medium")
                    with ui.row().classes("gap-2"):
                        ui.button(
                            "Copy Account No.",
                            icon="content_copy",
                            on_click=lambda: copy_text(state["selected_row_acc"], "Account No. copied"),
                        ).props("flat dense no-caps color=primary")
                        ui.button(
                            "Sign In",
                            icon="login",
                            on_click=lambda: open_signin_dialog(state["selected_row_acc"]),
                        ).props("unelevated dense no-caps color=primary").classes("px-3 rounded-lg")

                def on_table_select(e: Any) -> None:
                    if e.selection:
                        row = e.selection[0]
                        state["selected_row_acc"] = str(row["accountNo"])
                        selected_label.text = f"Selected: {row['name']} ({row['accountNo']}) · {row['balance_fmt']}"
                        selected_bar.set_visibility(True)
                    else:
                        state["selected_row_acc"] = ""
                        selected_bar.set_visibility(False)

                accounts_table = (
                    ui.table(
                        columns=columns,
                        rows=[],
                        row_key="accountNo",
                        selection="single",
                        pagination=8,
                        on_select=on_table_select,
                    )
                    .classes("w-full")
                    .props("flat bordered")
                )
                accounts_table.add_slot(
                    "body-cell-balance",
                    '<q-td :props="props" class="tabular-nums font-semibold">{{ props.row.balance_fmt }}</q-td>',
                )

                def on_search_change(e: Any) -> None:
                    state["search"] = (e.value or "").strip().lower()
                    refresh_table()

                search_input.on_value_change(on_search_change)

        # ── 2. OPEN ACCOUNT VIEW ────────────────────────────────────────────
        create_panel = ui.column().classes("w-full gap-6")
        panels["create"] = create_panel

        with create_panel:
            with ui.column().classes("gap-0.5"):
                ui.label("Open a New Bank Account").classes("text-2xl font-bold tracking-tight")
                ui.label("Requirements: Age 18+, 10-digit mobile number, valid email, and a 4-digit PIN.").classes(
                    "text-sm text-slate-500 dark:text-slate-400"
                )

            with ui.row().classes("w-full grid grid-cols-1 lg:grid-cols-3 gap-6 items-start"):
                with ui.card().classes("lg:col-span-2 p-6 glass-card gap-4"):
                    ui.label("Applicant Information").classes("text-base font-bold")
                    with ui.row().classes("w-full gap-4 flex-wrap"):
                        c_name = ui.input("Full Name", placeholder="e.g. Priya Sharma").props("outlined").classes(
                            "flex-1 min-w-[220px]"
                        )
                        c_age = (
                            ui.number("Age", placeholder="18+", min=18, max=130, precision=0)
                            .props("outlined")
                            .classes("w-36")
                        )
                    with ui.row().classes("w-full gap-4 flex-wrap"):
                        c_phone = (
                            ui.input("Mobile Number (10 digits)", placeholder="e.g. 9876543210")
                            .props("outlined maxlength=10")
                            .classes("flex-1 min-w-[220px]")
                        )
                        c_email = ui.input("Email Address", placeholder="e.g. priya@example.com").props("outlined").classes(
                            "flex-1 min-w-[220px]"
                        )
                    c_pin = (
                        ui.input(
                            "Create 4-Digit PIN (cannot start with 0)",
                            placeholder="XXXX",
                            password=True,
                            password_toggle_button=True,
                        )
                        .props("outlined maxlength=4")
                        .classes("w-64")
                    )

                    created_result_box = ui.column().classes("w-full")

                    def handle_create() -> None:
                        try:
                            new_acc = service.create_account(
                                c_name.value,
                                c_age.value if c_age.value is not None else "",
                                c_phone.value,
                                c_email.value,
                                c_pin.value,
                            )
                        except BankError as exc:
                            notify_err(str(exc))
                            return

                        pin_used = (c_pin.value or "").strip()
                        set_active_session(new_acc, pin_used)
                        notify_ok(f"Account created! Account No.: {new_acc['accountNo.']}")

                        created_result_box.clear()
                        with created_result_box:
                            with ui.card().classes(
                                "w-full p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 "
                                "border border-emerald-200 dark:border-emerald-800 mt-2"
                            ):
                                with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                                    with ui.column().classes("gap-0.5"):
                                        ui.label("Account Created & Signed In").classes(
                                            "text-sm font-bold text-emerald-800 dark:text-emerald-300"
                                        )
                                        ui.label(
                                            f"Account No.: {new_acc['accountNo.']}  |  Holder: {new_acc['name']}"
                                        ).classes("text-sm tabular-nums")
                                    ui.button(
                                        "Copy Account No.",
                                        icon="content_copy",
                                        on_click=lambda acc_no=new_acc["accountNo."]: copy_text(
                                            acc_no, "Account No. copied"
                                        ),
                                    ).props("unelevated dense color=positive no-caps").classes("rounded-lg px-3")

                        c_name.value = ""
                        c_age.value = None
                        c_phone.value = ""
                        c_email.value = ""
                        c_pin.value = ""

                    with ui.row().classes("w-full justify-end gap-3 mt-2"):
                        ui.button(
                            "Clear",
                            on_click=lambda: (
                                setattr(c_name, "value", ""),
                                setattr(c_age, "value", None),
                                setattr(c_phone, "value", ""),
                                setattr(c_email, "value", ""),
                                setattr(c_pin, "value", ""),
                                created_result_box.clear(),
                            ),
                        ).props("flat no-caps")
                        ui.button("Create Bank Account", icon="check_circle", on_click=handle_create).props(
                            "unelevated color=primary no-caps"
                        ).classes("rounded-xl px-5")

                with ui.card().classes("p-6 glass-card gap-3"):
                    ui.label("Account Rules").classes("text-base font-bold")
                    for icon_name, text in [
                        ("verified_user", "Unique 6-character Account No. generated automatically."),
                        ("cake", "Applicant must be 18 years or older."),
                        ("call", "Mobile number must contain exactly 10 digits."),
                        ("pin", "Security PIN must be 4 digits (1000-9999)."),
                        ("savings", "Opening balance starts at $0 and saves to data.json."),
                    ]:
                        with ui.row().classes("items-start gap-2.5 no-wrap"):
                            ui.icon(icon_name, size="18px").classes("text-blue-600 mt-0.5")
                            ui.label(text).classes("text-xs text-slate-600 dark:text-slate-300 leading-relaxed")

        # ── 3. DEPOSIT VIEW ─────────────────────────────────────────────────
        deposit_panel = ui.column().classes("w-full gap-6")
        panels["deposit"] = deposit_panel

        with deposit_panel:
            with ui.column().classes("gap-0.5"):
                ui.label("Deposit Funds").classes("text-2xl font-bold tracking-tight")
                ui.label(f"Instant cash deposit up to {format_currency(MAX_DEPOSIT_AMOUNT)} per transaction.").classes(
                    "text-sm text-slate-500 dark:text-slate-400"
                )

            with ui.card().classes("w-full max-w-2xl p-6 glass-card gap-4"):
                dep_cred_col = ui.column().classes("w-full gap-2")
                dep_acc, dep_pin = credential_pair(dep_cred_col)

                dep_amount = (
                    ui.number(
                        "Deposit Amount",
                        placeholder="Enter amount",
                        min=1,
                        max=MAX_DEPOSIT_AMOUNT,
                        precision=0,
                        step=1,
                        prefix="$",
                    )
                    .props("outlined")
                    .classes("w-full")
                )

                with ui.row().classes("items-center gap-2 flex-wrap"):
                    ui.label("Quick add:").classes("text-xs text-slate-500")
                    for preset in (500, 1000, 5000, 25000):
                        ui.button(
                            f"+{format_currency(preset)}",
                            on_click=lambda p=preset: setattr(
                                dep_amount, "value", int((dep_amount.value or 0) + p)
                            ),
                        ).props("outline dense size=sm no-caps").classes("rounded-lg")

                dep_feedback = ui.column().classes("w-full")

                def handle_deposit() -> None:
                    try:
                        updated = service.deposit(
                            dep_acc.value,
                            dep_pin.value,
                            dep_amount.value if dep_amount.value is not None else "",
                        )
                    except BankError as exc:
                        notify_err(str(exc))
                        return

                    set_active_session(updated, dep_pin.value)
                    notify_ok(f"Deposited! New balance: {format_currency(updated['balance'])}")
                    dep_amount.value = None
                    dep_feedback.clear()
                    with dep_feedback:
                        ui.label(
                            f"Deposit confirmed for {updated['name']} · New Balance: {format_currency(updated['balance'])}"
                        ).classes("text-sm font-semibold text-emerald-600 dark:text-emerald-400 tabular-nums")

                with ui.row().classes("w-full justify-end mt-2"):
                    ui.button("Confirm Deposit", icon="south_west", on_click=handle_deposit).props(
                        "unelevated color=secondary no-caps"
                    ).classes("rounded-xl px-5")

        # ── 4. WITHDRAW VIEW ────────────────────────────────────────────────
        withdraw_panel = ui.column().classes("w-full gap-6")
        panels["withdraw"] = withdraw_panel

        with withdraw_panel:
            with ui.column().classes("gap-0.5"):
                ui.label("Withdraw Funds").classes("text-2xl font-bold tracking-tight")
                ui.label("Withdraw directly from your verified account balance.").classes(
                    "text-sm text-slate-500 dark:text-slate-400"
                )

            with ui.card().classes("w-full max-w-2xl p-6 glass-card gap-4"):
                wd_cred_col = ui.column().classes("w-full gap-2")
                wd_acc, wd_pin = credential_pair(wd_cred_col)

                wd_amount = (
                    ui.number(
                        "Withdrawal Amount",
                        placeholder="Enter amount",
                        min=1,
                        precision=0,
                        step=1,
                        prefix="$",
                    )
                    .props("outlined")
                    .classes("w-full")
                )

                with ui.row().classes("items-center gap-2 flex-wrap"):
                    ui.label("Quick select:").classes("text-xs text-slate-500")
                    for preset in (100, 500, 1000, 5000):
                        ui.button(
                            format_currency(preset),
                            on_click=lambda p=preset: setattr(wd_amount, "value", p),
                        ).props("outline dense size=sm no-caps").classes("rounded-lg")

                wd_feedback = ui.column().classes("w-full")

                def handle_withdraw() -> None:
                    try:
                        updated = service.withdraw(
                            wd_acc.value,
                            wd_pin.value,
                            wd_amount.value if wd_amount.value is not None else "",
                        )
                    except BankError as exc:
                        notify_err(str(exc))
                        return

                    set_active_session(updated, wd_pin.value)
                    notify_ok(f"Withdrawal complete! New balance: {format_currency(updated['balance'])}")
                    wd_amount.value = None
                    wd_feedback.clear()
                    with wd_feedback:
                        ui.label(
                            f"Withdrawn successfully for {updated['name']} · Remaining Balance: {format_currency(updated['balance'])}"
                        ).classes("text-sm font-semibold text-blue-600 dark:text-blue-400 tabular-nums")

                with ui.row().classes("w-full justify-end mt-2"):
                    ui.button("Confirm Withdrawal", icon="north_east", on_click=handle_withdraw).props(
                        "unelevated color=primary no-caps"
                    ).classes("rounded-xl px-5")

        # ── 5. ACCOUNT DETAILS VIEW ─────────────────────────────────────────
        details_panel = ui.column().classes("w-full gap-6")
        panels["details"] = details_panel

        with details_panel:
            with ui.column().classes("gap-0.5"):
                ui.label("Account Details").classes("text-2xl font-bold tracking-tight")
                ui.label("Authenticate with your Account No. and PIN to inspect full account details.").classes(
                    "text-sm text-slate-500 dark:text-slate-400"
                )

            with ui.card().classes("w-full max-w-3xl p-6 glass-card gap-4"):
                det_cred_col = ui.column().classes("w-full gap-2")
                det_acc, det_pin = credential_pair(det_cred_col)

                def handle_lookup() -> None:
                    try:
                        acc = service.authenticate(det_acc.value, det_pin.value)
                    except BankError as exc:
                        notify_err(str(exc))
                        return
                    set_active_session(acc, det_pin.value)
                    notify_ok(f"Verified account {acc['accountNo.']}.")

                ui.button("Verify & Show Details", icon="visibility", on_click=handle_lookup).props(
                    "unelevated color=primary no-caps"
                ).classes("rounded-xl self-end")

            details_card_container = ui.column().classes("w-full max-w-3xl")

        # ── 6. UPDATE PROFILE VIEW ──────────────────────────────────────────
        update_panel = ui.column().classes("w-full gap-6")
        panels["update"] = update_panel

        with update_panel:
            with ui.column().classes("gap-0.5"):
                ui.label("Update Account Details").classes("text-2xl font-bold tracking-tight")
                ui.label(
                    "Account No. and Balance cannot be modified directly. Leave any field blank to keep its current value."
                ).classes("text-sm text-slate-500 dark:text-slate-400")

            with ui.card().classes("w-full max-w-3xl p-6 glass-card gap-4"):
                upd_cred_col = ui.column().classes("w-full gap-2")
                upd_acc, upd_pin = credential_pair(upd_cred_col)

                upd_current_hint = ui.label("").classes("text-xs text-slate-500 dark:text-slate-400")

                with ui.row().classes("w-full gap-4 flex-wrap"):
                    u_name = ui.input("New Full Name (optional)").props("outlined dense clearable").classes(
                        "flex-1 min-w-[220px]"
                    )
                    u_age = ui.input("New Age (optional, 18+)").props("outlined dense clearable").classes("w-44")
                with ui.row().classes("w-full gap-4 flex-wrap"):
                    u_phone = ui.input("New 10-Digit Phone (optional)").props(
                        "outlined dense clearable maxlength=10"
                    ).classes("flex-1 min-w-[220px]")
                    u_email = ui.input("New Email (optional)").props("outlined dense clearable").classes(
                        "flex-1 min-w-[220px]"
                    )
                u_new_pin = (
                    ui.input(
                        "New 4-Digit PIN (optional)",
                        password=True,
                        password_toggle_button=True,
                    )
                    .props("outlined dense clearable maxlength=4")
                    .classes("w-64")
                )

                def prefill_update_placeholders() -> None:
                    acc = state.get("account")
                    if acc:
                        upd_current_hint.text = (
                            f"Current profile: {acc['name']} · Age {acc['age']} · "
                            f"Phone {acc['Phone']} · {acc['email']}"
                        )
                    else:
                        upd_current_hint.text = "Verify an account or load current profile to preview values."

                def load_profile_for_update() -> None:
                    try:
                        acc = service.authenticate(upd_acc.value, upd_pin.value)
                    except BankError as exc:
                        notify_err(str(exc))
                        return
                    set_active_session(acc, upd_pin.value)
                    prefill_update_placeholders()
                    notify_ok("Profile loaded. Enter any fields you wish to change.")

                def handle_update() -> None:
                    try:
                        updated = service.update_details(
                            upd_acc.value,
                            upd_pin.value,
                            name=u_name.value,
                            age=u_age.value,
                            phone=u_phone.value,
                            email=u_email.value,
                            new_pin=u_new_pin.value,
                        )
                    except BankError as exc:
                        notify_err(str(exc))
                        return

                    new_pin_clean = (u_new_pin.value or "").strip()
                    active_pin = new_pin_clean if new_pin_clean else upd_pin.value
                    set_active_session(updated, active_pin)
                    u_name.value = ""
                    u_age.value = ""
                    u_phone.value = ""
                    u_email.value = ""
                    u_new_pin.value = ""
                    prefill_update_placeholders()
                    notify_ok("Account details updated successfully!")

                with ui.row().classes("w-full justify-between items-center mt-2 flex-wrap gap-2"):
                    ui.button("Load Current Profile", icon="sync", on_click=load_profile_for_update).props(
                        "outline no-caps"
                    ).classes("rounded-xl")
                    ui.button("Save Changes", icon="save", on_click=handle_update).props(
                        "unelevated color=primary no-caps"
                    ).classes("rounded-xl px-5")

        # ── 7. DELETE ACCOUNT VIEW ──────────────────────────────────────────
        delete_panel = ui.column().classes("w-full gap-6")
        panels["delete"] = delete_panel

        with delete_panel:
            with ui.column().classes("gap-0.5"):
                ui.label("Close & Delete Account").classes("text-2xl font-bold tracking-tight text-red-600")
                ui.label("Permanently remove an account and its balance record from data.json.").classes(
                    "text-sm text-slate-500 dark:text-slate-400"
                )

            with ui.card().classes("w-full max-w-2xl p-6 glass-card border-red-200 dark:border-red-900/60 gap-4"):
                with ui.row().classes(
                    "items-center gap-3 p-3 rounded-xl bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300"
                ):
                    ui.icon("warning", size="22px")
                    ui.label("This action is permanent and cannot be undone.").classes("text-sm font-medium")

                del_cred_col = ui.column().classes("w-full gap-2")
                del_acc, del_pin = credential_pair(del_cred_col)
                pending_delete: dict[str, Any] = {"acc": None}

                with ui.dialog() as delete_dlg, ui.card().classes("w-96 p-6 glass-card"):
                    ui.label("Confirm Account Deletion").classes("text-lg font-bold text-red-600")
                    delete_confirm_msg = ui.label("").classes(
                        "text-sm text-slate-600 dark:text-slate-300 my-3"
                    )

                    def execute_delete() -> None:
                        target_acc = pending_delete["acc"]
                        if not target_acc:
                            delete_dlg.close()
                            return
                        try:
                            service.delete_account(del_acc.value, del_pin.value)
                        except BankError as exc:
                            notify_err(str(exc))
                            delete_dlg.close()
                            return
                        if state["account_no"] == target_acc["accountNo."]:
                            state["account"] = None
                            state["account_no"] = ""
                            state["pin"] = ""
                            dep_feedback.clear()
                            wd_feedback.clear()
                            created_result_box.clear()
                            sync_credential_inputs()
                        pending_delete["acc"] = None
                        delete_dlg.close()
                        refresh_all()
                        notify_ok(f"Account {target_acc['accountNo.']} deleted permanently.")

                    with ui.row().classes("w-full justify-end gap-2 mt-3"):
                        ui.button("Cancel", on_click=delete_dlg.close).props("flat no-caps")
                        ui.button("Delete Permanently", icon="delete_forever", on_click=execute_delete).props(
                            "unelevated color=negative no-caps"
                        )

                def confirm_delete_dialog() -> None:
                    try:
                        acc = service.authenticate(del_acc.value, del_pin.value)
                    except BankError as exc:
                        notify_err(str(exc))
                        return
                    pending_delete["acc"] = acc
                    delete_confirm_msg.text = (
                        f"Are you sure you want to permanently delete {acc['name']}'s account "
                        f"({acc['accountNo.']}) with balance {format_currency(acc['balance'])}?"
                    )
                    delete_dlg.open()

                with ui.row().classes("w-full justify-end mt-2"):
                    ui.button("Delete Account", icon="delete_forever", on_click=confirm_delete_dialog).props(
                        "unelevated color=negative no-caps"
                    ).classes("rounded-xl px-5")

    # ── Dynamic Refresh Helpers ─────────────────────────────────────────────
    def refresh_kpis() -> None:
        accounts = service.list_public_summaries()
        total_accounts = len(accounts)
        total_balance = sum(a["balance"] for a in accounts)
        highest_balance = max((a["balance"] for a in accounts), default=0)

        kpi_row.clear()
        with kpi_row:
            for title, val, subtitle, icon, icon_bg in [
                (
                    "Total Accounts",
                    str(total_accounts),
                    "Active customer profiles",
                    "groups",
                    "bg-blue-100 text-blue-700 dark:bg-blue-900/50 dark:text-blue-300",
                ),
                (
                    "Total Bank Reserves",
                    format_currency(total_balance),
                    "Combined customer balances",
                    "account_balance_wallet",
                    "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300",
                ),
                (
                    "Top Account Balance",
                    format_currency(highest_balance),
                    "Highest single account",
                    "trending_up",
                    "bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300",
                ),
            ]:
                with ui.card().classes("p-5 glass-card"):
                    with ui.row().classes("w-full items-start justify-between"):
                        with ui.column().classes("gap-1"):
                            ui.label(title).classes("text-xs font-semibold uppercase tracking-wider text-slate-500")
                            ui.label(val).classes("text-2xl font-extrabold tabular-nums")
                            ui.label(subtitle).classes("text-xs text-slate-400")
                        with ui.element("div").classes(f"w-10 h-10 rounded-xl flex items-center justify-center {icon_bg}"):
                            ui.icon(icon, size="22px")

    def refresh_table() -> None:
        summaries = service.list_public_summaries()
        query = state["search"]
        if query:
            summaries = [
                s
                for s in summaries
                if query in str(s["name"]).lower()
                or query in str(s["accountNo"]).lower()
                or query in str(s["email"]).lower()
            ]
        for s in summaries:
            s["balance_fmt"] = format_currency(s["balance"])
        visible_acc_nos = {str(s["accountNo"]) for s in summaries}
        if state["selected_row_acc"] and state["selected_row_acc"] not in visible_acc_nos:
            state["selected_row_acc"] = ""
            accounts_table.selected = []
            selected_bar.set_visibility(False)
        accounts_table.rows = summaries
        accounts_table.update()

    def refresh_session_chrome() -> None:
        acc = state.get("account")
        session_badge_container.clear()
        with session_badge_container:
            if acc:
                with ui.row().classes(
                    "items-center gap-2 px-3 py-1 rounded-full bg-blue-50 dark:bg-blue-950/60 "
                    "border border-blue-200 dark:border-blue-800"
                ):
                    ui.icon("verified_user", size="16px").classes("text-blue-600")
                    ui.label(
                        f"{acc['name']} ({acc['accountNo.']}) · {format_currency(acc['balance'])}"
                    ).classes("text-xs font-semibold tabular-nums")
                    ui.button(icon="logout", on_click=clear_active_session).props(
                        "flat round dense size=xs"
                    ).tooltip("Sign Out")
            else:
                ui.button("Sign In", icon="login", on_click=lambda: open_signin_dialog()).props(
                    "outline dense color=primary no-caps"
                ).classes("rounded-full px-3")

        sidebar_session_col.clear()
        with sidebar_session_col:
            if acc:
                ui.label(acc["name"]).classes("text-sm font-bold truncate w-full")
                ui.label(f"Acc: {acc['accountNo.']}").classes("text-xs text-slate-500 tabular-nums")
                ui.label(format_currency(acc["balance"])).classes(
                    "text-lg font-extrabold text-emerald-600 dark:text-emerald-400 tabular-nums"
                )
                with ui.row().classes("w-full gap-1.5 mt-1"):
                    ui.button("Details", on_click=lambda: switch_view("details")).props(
                        "flat dense size=sm no-caps color=primary"
                    )
                    ui.button("Sign Out", on_click=clear_active_session).props(
                        "flat dense size=sm no-caps color=grey"
                    )
            else:
                ui.label("Not signed in").classes("text-xs text-slate-500")
                ui.button("Verify Account", icon="login", on_click=lambda: open_signin_dialog()).props(
                    "unelevated dense size=sm color=primary no-caps"
                ).classes("w-full rounded-lg")

    def refresh_details_card() -> None:
        acc = state.get("account")
        details_card_container.clear()
        with details_card_container:
            if not acc:
                with ui.card().classes("w-full p-6 glass-card items-center text-center"):
                    ui.icon("lock", size="32px").classes("text-slate-400")
                    ui.label("No active account verified yet").classes("text-sm font-semibold mt-1")
                    ui.label("Enter your Account No. and PIN above to view your digital account card.").classes(
                        "text-xs text-slate-500"
                    )
                return

            with ui.card().classes("w-full p-6 rounded-2xl text-white bank-card-gradient shadow-lg"):
                with ui.row().classes("w-full items-start justify-between"):
                    with ui.column().classes("gap-0.5"):
                        ui.label("VAULTCORE DIGITAL ACCOUNT").classes("text-[11px] tracking-widest opacity-80")
                        ui.label(acc["name"]).classes("text-2xl font-bold")
                    ui.icon("contactless", size="28px").classes("opacity-80")

                ui.label(format_currency(acc["balance"])).classes("text-4xl font-extrabold tabular-nums my-4")

                with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                    with ui.row().classes("items-center gap-2"):
                        ui.label(f"Account No.: {acc['accountNo.']}").classes("text-sm font-semibold tabular-nums")
                        ui.button(
                            icon="content_copy",
                            on_click=lambda a=acc["accountNo."]: copy_text(a, "Account No. copied"),
                        ).props("flat round dense size=sm color=white")
                    ui.label(f"Email: {acc['email']}  ·  Phone: {acc['Phone']}  ·  Age: {acc['age']}").classes(
                        "text-xs opacity-90"
                    )

            with ui.row().classes("w-full gap-2 mt-3 flex-wrap"):
                ui.button("Deposit", icon="south_west", on_click=lambda: switch_view("deposit")).props(
                    "unelevated color=secondary no-caps"
                ).classes("rounded-xl")
                ui.button("Withdraw", icon="north_east", on_click=lambda: switch_view("withdraw")).props(
                    "outline color=primary no-caps"
                ).classes("rounded-xl")
                ui.button("Edit Profile", icon="manage_accounts", on_click=lambda: switch_view("update")).props(
                    "outline color=primary no-caps"
                ).classes("rounded-xl")

    def refresh_all() -> None:
        reload_active_account_if_any()
        refresh_kpis()
        refresh_table()
        refresh_session_chrome()
        refresh_details_card()
        if state["view"] == "update":
            prefill_update_placeholders()

    refresh_all()
    switch_view("dashboard")


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(main_page, title="VaultCore Bank · Management UI", favicon="🏦", port=8080, reload=False)