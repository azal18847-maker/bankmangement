import json
from pathlib import Path
import pytest

from bank_service import BankError, BankService, MAX_DEPOSIT_AMOUNT


def make_service(tmp_path: Path) -> BankService:
    db = tmp_path / "data.json"
    db.write_text("[]", encoding="utf-8")
    return BankService(db)


def test_db_initialization_and_corrupted_handling(tmp_path: Path) -> None:
    missing_db = tmp_path / "nested" / "data.json"
    svc = BankService(missing_db)
    assert missing_db.exists()
    assert svc.load_accounts() == []

    missing_db.write_text("", encoding="utf-8")
    assert svc.load_accounts() == []

    missing_db.write_text('{"not": "a list"}', encoding="utf-8")
    with pytest.raises(BankError, match="corrupted"):
        svc.load_accounts()


def test_choice1_create_account_valid_boundaries_and_errors(tmp_path: Path) -> None:
    svc = make_service(tmp_path)

    # Boundaries: age 18, formatted phone, whitespace trimmed
    acc1 = svc.create_account("  Al  ", 18, "987-654-3210", " al@example.com ", "1000")
    assert acc1["name"] == "Al"
    assert acc1["age"] == 18
    assert acc1["Phone"] == 9876543210
    assert acc1["email"] == "al@example.com"
    assert "Pin" not in acc1 and "PinHash" not in acc1
    assert acc1["balance"] == 0
    assert len(acc1["accountNo."]) == 6

    acc2 = svc.create_account("Elder User", 130, "1234567890", "elder@example.org", "9999")
    assert acc2["accountNo."] != acc1["accountNo."]

    # Invalid cases
    invalid_cases = [
        ("A", 20, "9876543210", "a@b.com", "1234", "at least 2"),
        ("   ", 20, "9876543210", "a@b.com", "1234", "at least 2"),
        ("Bob", 17, "9876543210", "a@b.com", "1234", "18 or older"),
        ("Bob", 131, "9876543210", "a@b.com", "1234", "18-130"),
        ("Bob", "abc", "9876543210", "a@b.com", "1234", "whole number"),
        ("Bob", True, "9876543210", "a@b.com", "1234", "valid number"),
        ("Bob", 25, "123456789", "a@b.com", "1234", "10 digits"),
        ("Bob", 25, "12345678901", "a@b.com", "1234", "10 digits"),
        ("Bob", 25, "9876543210", "not-an-email", "1234", "valid email"),
        ("Bob", 25, "9876543210", "a@b.com", "123", "4 digits"),
        ("Bob", 25, "9876543210", "a@b.com", "12345", "4 digits"),
        ("Bob", 25, "9876543210", "a@b.com", "0123", "cannot start with 0"),
        ("Bob", 25, "9876543210", "a@b.com", "abcd", "4 digits"),
    ]
    for name, age, phone, email, pin, msg in invalid_cases:
        with pytest.raises(BankError, match=msg):
            svc.create_account(name, age, phone, email, pin)


def test_choice2_deposit_all_cases(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Depositor", 30, "9876543210", "dep@example.com", "2345")
    acc_no = acc["accountNo."]

    assert svc.deposit(acc_no, "2345", 1)["balance"] == 1
    assert svc.deposit(acc_no, 2345, MAX_DEPOSIT_AMOUNT)["balance"] == 1 + MAX_DEPOSIT_AMOUNT

    for bad_amount, msg in [
        (0, "greater than 0"),
        (-50, "greater than 0"),
        (MAX_DEPOSIT_AMOUNT + 1, "cannot exceed"),
        ("abc", "whole number"),
        (False, "valid number"),
    ]:
        with pytest.raises(BankError, match=msg):
            svc.deposit(acc_no, 2345, bad_amount)

    with pytest.raises(BankError, match="Invalid account number or PIN"):
        svc.deposit(acc_no, "9999", 100)
    with pytest.raises(BankError, match="Account number is required"):
        svc.deposit("   ", "2345", 100)
    with pytest.raises(BankError, match="4-digit number"):
        svc.deposit(acc_no, "abcd", 100)


def test_choice3_withdraw_all_cases(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Withdrawer", 32, "9876543210", "wd@example.com", "3456")
    acc_no = acc["accountNo."]
    svc.deposit(acc_no, 3456, 5000)

    assert svc.withdraw(acc_no, 3456, 1250)["balance"] == 3750
    assert svc.withdraw(acc_no, 3456, 3750)["balance"] == 0

    with pytest.raises(BankError, match="Insufficient balance"):
        svc.withdraw(acc_no, 3456, 1)
    for bad_amount, msg in [(0, "greater than 0"), (-10, "greater than 0"), ("xyz", "whole number")]:
        with pytest.raises(BankError, match=msg):
            svc.withdraw(acc_no, 3456, bad_amount)
    with pytest.raises(BankError, match="Invalid account number or PIN"):
        svc.withdraw("WRONG1", 3456, 10)


def test_choice4_show_details_and_public_summaries(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Viewer", 24, "9876543210", "view@example.com", "5678")
    svc.deposit(acc["accountNo."], 5678, 900)

    details = svc.authenticate(acc["accountNo."], "5678")
    assert details["name"] == "Viewer"
    assert details["balance"] == 900
    assert "Pin" not in details and "PinHash" not in details

    summaries = svc.list_public_summaries()
    assert len(summaries) == 1
    assert summaries[0]["accountNo"] == acc["accountNo."]
    assert summaries[0]["balance"] == 900
    assert "Pin" not in summaries[0]

    with pytest.raises(BankError, match="Invalid account number or PIN"):
        svc.authenticate(acc["accountNo."], "0000")


def test_choice5_update_details_partial_full_and_errors(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Original Name", 28, "9876543210", "orig@example.com", "4321")
    acc_no = acc["accountNo."]
    svc.deposit(acc_no, 4321, 1200)

    # All blank -> everything preserved including balance and accountNo.
    unchanged = svc.update_details(
        acc_no, 4321, name="", age="", phone="", email="", new_pin=""
    )
    assert unchanged == svc.authenticate(acc_no, 4321)

    # Invalid updates fail without mutating DB
    with pytest.raises(BankError, match="18 or older"):
        svc.update_details(acc_no, 4321, age="16")
    with pytest.raises(BankError, match="cannot start with 0"):
        svc.update_details(acc_no, 4321, new_pin="0999")
    assert svc.authenticate(acc_no, 4321)["age"] == 28

    # Full update including PIN change
    updated = svc.update_details(
        acc_no,
        4321,
        name="Updated Name",
        age="35",
        phone="1122334455",
        email="new@example.com",
        new_pin="8765",
    )
    assert updated["name"] == "Updated Name"
    assert updated["age"] == 35
    assert updated["Phone"] == 1122334455
    assert updated["email"] == "new@example.com"
    assert updated["accountNo."] == acc_no
    assert updated["balance"] == 1200

    with pytest.raises(BankError, match="Invalid account number or PIN"):
        svc.authenticate(acc_no, 4321)
    assert svc.authenticate(acc_no, 8765)["name"] == "Updated Name"


def test_choice6_delete_account_preserves_others(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc1 = svc.create_account("Keep Me", 22, "9876543210", "keep@example.com", "1111")
    acc2 = svc.create_account("Delete Me", 25, "9876543211", "del@example.com", "2222")

    with pytest.raises(BankError, match="Invalid account number or PIN"):
        svc.delete_account(acc2["accountNo."], "9999")

    removed = svc.delete_account(acc2["accountNo."], "2222")
    assert removed["accountNo."] == acc2["accountNo."]

    remaining = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))
    assert len(remaining) == 1
    assert remaining[0]["accountNo."] == acc1["accountNo."]

    with pytest.raises(BankError, match="Invalid account number or PIN"):
        svc.authenticate(acc2["accountNo."], "2222")


def test_pin_is_stored_as_salted_hash(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Hashed", 30, "9876543210", "h@example.com", "4567")
    raw = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))[0]
    assert "Pin" not in raw
    assert raw["PinHash"].startswith("pbkdf2$")
    assert "4567" not in raw["PinHash"]
    assert svc.authenticate(acc["accountNo."], "4567")["name"] == "Hashed"


def test_legacy_plain_pin_is_migrated(tmp_path: Path) -> None:
    db = tmp_path / "data.json"
    db.write_text(
        json.dumps([{"name": "Old", "age": 20, "Phone": 9876543210, "email": "o@x.com",
                     "Pin": 7894, "accountNo.": "abc123", "balance": 10}]),
        encoding="utf-8",
    )
    svc = BankService(db)
    assert svc.authenticate("abc123", "7894")["balance"] == 10
    assert "Pin" not in json.loads(db.read_text(encoding="utf-8"))[0]


def test_account_locks_after_three_wrong_pins(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Locky", 30, "9876543210", "l@example.com", "4567")
    no = acc["accountNo."]
    with pytest.raises(BankError, match="2 attempt"):
        svc.authenticate(no, "1111")
    with pytest.raises(BankError, match="1 attempt"):
        svc.authenticate(no, "1111")
    with pytest.raises(BankError, match="locked"):
        svc.authenticate(no, "1111")
    # even the correct PIN is refused while locked
    with pytest.raises(BankError, match="locked"):
        svc.authenticate(no, "4567")


def test_successful_login_resets_failed_attempts(tmp_path: Path) -> None:
    svc = make_service(tmp_path)
    acc = svc.create_account("Resetty", 30, "9876543210", "r@example.com", "4567")
    no = acc["accountNo."]
    for _ in range(2):
        with pytest.raises(BankError):
            svc.authenticate(no, "1111")
    assert svc.authenticate(no, "4567")["name"] == "Resetty"
    with pytest.raises(BankError, match="2 attempt"):
        svc.authenticate(no, "1111")