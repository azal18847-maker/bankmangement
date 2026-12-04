from pathlib import Path
import pytest
from nicegui import ui
from nicegui.testing import user_simulation

import app as bank_app
from bank_service import BankService

pytestmark = pytest.mark.anyio


async def test_all_ui_choices_and_interactions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    db = tmp_path / "data.json"
    db.write_text("[]", encoding="utf-8")
    svc = BankService(db)
    seed = svc.create_account("Seed User", 40, "9998887776", "seed@bank.test", "1234")
    svc.deposit(seed["accountNo."], "1234", 500)
    monkeypatch.setattr(bank_app, "service", svc)

    async with user_simulation(bank_app.main_page) as user:
        await user.open("/")
        await user.should_see("VaultCore Bank")
        await user.should_see("Bank Overview")
        await user.should_see("$500")

        # Dark mode toggle
        dark_btns = [
            b
            for b in user.find(kind=ui.button).elements
            if b.props.get("icon") in {"dark_mode", "light_mode"}
        ]
        assert dark_btns
        dark_btns[0].run_method("click")
        dark_btns[0].run_method("click")

        # Dashboard search filtering & table refresh
        search_inputs = [
            i
            for i in user.find(kind=ui.input).elements
            if i.props.get("placeholder") == "Search name, email, or account..."
        ]
        assert len(search_inputs) == 1
        search_inputs[0].set_value("nonexistent")
        await user.should_see("Accounts Directory")
        search_inputs[0].set_value("")

        # Header Sign In dialog (test Cancel then valid Sign In then Sign Out)
        user.find(kind=ui.button, content="Sign In").click()
        await user.should_see("Sign In to Account")
        user.find(kind=ui.button, content="Cancel").click()

        user.find(kind=ui.button, content="Sign In").click()
        dlg_acc = list(user.find(kind=ui.input, content="Account No.").elements)[0]
        dlg_pin = [
            e
            for e in user.find(kind=ui.input, content="4-Digit PIN").elements
            if not e.props.get("placeholder")
        ][0]
        dlg_acc.set_value(seed["accountNo."])
        dlg_pin.set_value("1234")
        user.find(marker="signin-submit").click()
        await user.should_see(f"Signed in as Seed User ({seed['accountNo.']}).")

        # Sign Out from sidebar must not raise slot-deleted error
        user.find(kind=ui.button, content="Sign Out").click()
        await user.should_see("Signed out of active account.")

        # Choice 1: Open Account - validation error, Clear button, and valid creation
        user.find(kind=ui.button, content="Open Account").click()
        await user.should_see("Open a New Bank Account")

        user.find(kind=ui.input, content="Full Name").type("Alice UI")
        user.find(kind=ui.number, content="Age").type("15")
        user.find(kind=ui.input, content="Mobile Number (10 digits)").type("9876543210")
        user.find(kind=ui.input, content="Email Address").type("alice@ui.test")
        user.find(kind=ui.input, content="Create 4-Digit PIN (cannot start with 0)").type("4321")
        user.find(kind=ui.button, content="Create Bank Account").click()
        await user.should_see("Age must be 18 or older")

        # Clear button resets form
        user.find(kind=ui.button, content="Clear").click()
        assert list(user.find(kind=ui.input, content="Full Name").elements)[0].value == ""

        # Valid account creation
        user.find(kind=ui.input, content="Full Name").type("Alice UI")
        user.find(kind=ui.number, content="Age").type("29")
        user.find(kind=ui.input, content="Mobile Number (10 digits)").type("9876543210")
        user.find(kind=ui.input, content="Email Address").type("alice@ui.test")
        user.find(kind=ui.input, content="Create 4-Digit PIN (cannot start with 0)").type("4321")
        user.find(kind=ui.button, content="Create Bank Account").click()
        await user.should_see("Account Created & Signed In")

        created_acc = next(a for a in svc.load_accounts() if a["name"] == "Alice UI")
        acc_no = created_acc["accountNo."]

        # Choice 2: Deposit Funds (over-limit, fractional rejection, quick-add chips, valid deposit)
        user.find(kind=ui.button, content="Deposit Funds").click()
        await user.should_see("Deposit Amount")

        dep_num = list(user.find(kind=ui.number, content="Deposit Amount").elements)[0]
        dep_num.set_value(2000000)
        user.find(kind=ui.button, content="Confirm Deposit").click()
        await user.should_see("cannot exceed")

        dep_num.set_value(100.5)
        user.find(kind=ui.button, content="Confirm Deposit").click()
        await user.should_see("whole number")

        dep_num.set_value(None)
        user.find(kind=ui.button, content="+$500").click()
        user.find(kind=ui.button, content="+$1,000").click()
        user.find(kind=ui.button, content="Confirm Deposit").click()
        await user.should_see("Deposit confirmed for Alice UI")
        await user.should_see("$1,500")

        # Choice 3: Withdraw Funds (insufficient balance error, quick-select, valid withdraw)
        user.find(kind=ui.button, content="Withdraw Funds").click()
        await user.should_see("Withdrawal Amount")

        user.find(kind=ui.number, content="Withdrawal Amount").type("99999")
        user.find(kind=ui.button, content="Confirm Withdrawal").click()
        await user.should_see("Insufficient balance")

        user.find(kind=ui.button, content="$500").click()
        user.find(kind=ui.button, content="Confirm Withdrawal").click()
        await user.should_see("Remaining Balance: $1,000")

        # Choice 4: Account Details (signed-in view, sign out, failed lookup, valid re-verify)
        user.find(kind=ui.button, content="Account Details").click()
        await user.should_see("VAULTCORE DIGITAL ACCOUNT")
        await user.should_see("$1,000")

        user.find(kind=ui.button, content="Sign Out").click()
        await user.should_see("No active account verified yet")

        # Account Details panel inputs: placeholder="XXXX" uniquely identifies the panel PIN input
        det_acc_input = list(user.find(kind=ui.input, content="Account Number").elements)[0]
        det_pin_input = [
            e
            for e in user.find(kind=ui.input, content="4-Digit PIN").elements
            if e.props.get("placeholder") == "XXXX"
        ][0]
        det_acc_input.set_value(acc_no)
        det_pin_input.set_value("9999")
        user.find(kind=ui.button, content="Verify & Show Details").click()
        await user.should_see("Invalid account number or PIN")

        det_pin_input.set_value("4321")
        user.find(kind=ui.button, content="Verify & Show Details").click()
        await user.should_see("VAULTCORE DIGITAL ACCOUNT")

        # Choice 5: Update Profile (Load Current Profile, validation error, cleared None field, full update + PIN change)
        user.find(kind=ui.button, content="Update Profile").click()
        await user.should_see("Update Account Details")
        user.find(kind=ui.button, content="Load Current Profile").click()
        await user.should_see("Current profile: Alice UI")

        user.find(kind=ui.input, content="New Age (optional, 18+)").type("12")
        user.find(kind=ui.button, content="Save Changes").click()
        await user.should_see("18 or older")

        # Simulate Quasar clearable setting values to None
        list(user.find(kind=ui.input, content="New Age (optional, 18+)").elements)[0].set_value(None)
        list(user.find(kind=ui.input, content="New 4-Digit PIN (optional)").elements)[0].set_value(None)
        user.find(kind=ui.input, content="New Full Name (optional)").type("Alice Partial")
        user.find(kind=ui.button, content="Save Changes").click()
        await user.should_see("Account details updated successfully!")

        # Full update including PIN change
        user.find(kind=ui.input, content="New Full Name (optional)").type("Alice Updated")
        user.find(kind=ui.input, content="New Age (optional, 18+)").type("31")
        user.find(kind=ui.input, content="New 10-Digit Phone (optional)").type("1122334455")
        user.find(kind=ui.input, content="New Email (optional)").type("alice.updated@ui.test")
        user.find(kind=ui.input, content="New 4-Digit PIN (optional)").type("8765")
        user.find(kind=ui.button, content="Save Changes").click()
        await user.should_see("Alice Updated")

        # Choice 6: Close Account (Cancel dialog preserves account, Confirm deletes it)
        user.find(kind=ui.button, content="Close Account").click()
        await user.should_see("Close & Delete Account")
        user.find(kind=ui.button, content="Delete Account").click()
        await user.should_see("Confirm Account Deletion")
        user.find(kind=ui.button, content="Cancel").click()
        assert len(svc.load_accounts()) == 2

        user.find(kind=ui.button, content="Delete Account").click()
        await user.should_see("Confirm Account Deletion")
        user.find(kind=ui.button, content="Delete Permanently").click()
        await user.should_see("Not signed in")

        remaining = svc.load_accounts()
        assert len(remaining) == 1
        assert remaining[0]["accountNo."] == seed["accountNo."]
