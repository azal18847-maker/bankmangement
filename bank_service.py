from __future__ import annotations

import json
import random
import re
import string
from pathlib import Path
from typing import Any


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data.json"
MAX_DEPOSIT_AMOUNT = 1_000_000


class BankError(ValueError):
    """Raised when a bank operation fails validation or authentication."""


class BankService:
    """Thread-safe-enough JSON-backed bank account service compatible with data.json."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._ensure_db()

    def _ensure_db(self) -> None:
        if not self.db_path.exists():
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self.db_path.write_text("[]", encoding="utf-8")

    def load_accounts(self) -> list[dict[str, Any]]:
        self._ensure_db()
        raw = self.db_path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if not isinstance(data, list):
            raise BankError("Database file is corrupted: expected a JSON list.")
        return data

    def save_accounts(self, accounts: list[dict[str, Any]]) -> None:
        self.db_path.write_text(json.dumps(accounts, indent=2), encoding="utf-8")

    @staticmethod
    def _generate_account_number(existing: set[str]) -> str:
        for _ in range(100):
            digits = random.choices(string.digits, k=3)
            letters = random.choices(string.ascii_letters, k=2)
            special = random.choices("!@#$%^&*()", k=1)
            chars = digits + letters + special
            random.shuffle(chars)
            candidate = "".join(chars)
            if candidate not in existing:
                return candidate
        raise BankError("Unable to generate a unique account number. Please try again.")

    @staticmethod
    def _parse_int(value: Any, field_name: str) -> int:
        if isinstance(value, bool):
            raise BankError(f"{field_name} must be a valid number.")
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            if not value.is_integer():
                raise BankError(f"{field_name} must be a valid whole number.")
            return int(value)
        text = "" if value is None else str(value).strip()
        if not text or not re.fullmatch(r"-?\d+", text):
            raise BankError(f"{field_name} must be a valid whole number.")
        return int(text)

    @staticmethod
    def _validate_name(name: Any) -> str:
        cleaned = "" if name is None else str(name).strip()
        if len(cleaned) < 2:
            raise BankError("Name must be at least 2 characters long.")
        return cleaned

    @classmethod
    def _validate_age(cls, age: Any) -> int:
        parsed = cls._parse_int(age, "Age")
        if parsed < 18:
            raise BankError("Age must be 18 or older to hold a bank account.")
        if parsed > 130:
            raise BankError("Please enter a valid age (18-130).")
        return parsed

    @staticmethod
    def _validate_phone(phone: Any) -> int:
        raw = "" if phone is None else str(phone).strip()
        digits = re.sub(r"\D", "", raw)
        if len(digits) != 10:
            raise BankError("Mobile number must be exactly 10 digits.")
        return int(digits)

    @staticmethod
    def _validate_email(email: Any) -> str:
        cleaned = "" if email is None else str(email).strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cleaned):
            raise BankError("Please enter a valid email address.")
        return cleaned

    @classmethod
    def _validate_pin(cls, pin: Any) -> int:
        text = "" if pin is None else str(pin).strip()
        if not re.fullmatch(r"\d{4}", text):
            raise BankError("PIN must be exactly 4 digits.")
        if text.startswith("0"):
            # Preserve 4-digit integer compatibility with data.json schema where Pin is int.
            raise BankError("PIN must be 4 digits and cannot start with 0.")
        return int(text)

    @staticmethod
    def _find_account_index(
        accounts: list[dict[str, Any]], account_no: Any, pin: Any
    ) -> int:
        acc_clean = "" if account_no is None else str(account_no).strip()
        if not acc_clean:
            raise BankError("Account number is required.")
        pin_text = "" if pin is None else str(pin).strip()
        try:
            pin_int = int(pin_text)
        except ValueError as exc:
            raise BankError("PIN must be a 4-digit number.") from exc

        for idx, acc in enumerate(accounts):
            if acc.get("accountNo.") == acc_clean and acc.get("Pin") == pin_int:
                return idx
        raise BankError("Invalid account number or PIN.")

    def authenticate(self, account_no: str, pin: Any) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        return dict(accounts[idx])

    def create_account(
        self, name: str, age: Any, phone: Any, email: str, pin: Any
    ) -> dict[str, Any]:
        accounts = self.load_accounts()
        existing_numbers = {str(a.get("accountNo.", "")) for a in accounts}
        record = {
            "name": self._validate_name(name),
            "age": self._validate_age(age),
            "Phone": self._validate_phone(phone),
            "email": self._validate_email(email),
            "Pin": self._validate_pin(pin),
            "accountNo.": self._generate_account_number(existing_numbers),
            "balance": 0,
        }
        accounts.append(record)
        self.save_accounts(accounts)
        return dict(record)

    def deposit(self, account_no: str, pin: Any, amount: Any) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        parsed_amount = self._parse_int(amount, "Deposit amount")
        if parsed_amount <= 0:
            raise BankError("Deposit amount must be greater than 0.")
        if parsed_amount > MAX_DEPOSIT_AMOUNT:
            raise BankError(
                f"Deposit amount cannot exceed {MAX_DEPOSIT_AMOUNT:,} in a single transaction."
            )
        accounts[idx]["balance"] = int(accounts[idx].get("balance", 0)) + parsed_amount
        self.save_accounts(accounts)
        return dict(accounts[idx])

    def withdraw(self, account_no: str, pin: Any, amount: Any) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        parsed_amount = self._parse_int(amount, "Withdrawal amount")
        if parsed_amount <= 0:
            raise BankError("Withdrawal amount must be greater than 0.")
        current_balance = int(accounts[idx].get("balance", 0))
        if current_balance < parsed_amount:
            raise BankError(
                f"Insufficient balance. Available balance is ${current_balance:,}."
            )
        accounts[idx]["balance"] = current_balance - parsed_amount
        self.save_accounts(accounts)
        return dict(accounts[idx])

    def update_details(
        self,
        account_no: str,
        pin: Any,
        *,
        name: str | None = None,
        age: Any = None,
        phone: Any = None,
        email: str | None = None,
        new_pin: Any = None,
    ) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        current = dict(accounts[idx])

        if name is not None and str(name).strip() != "":
            current["name"] = self._validate_name(str(name))
        if age is not None and str(age).strip() != "":
            current["age"] = self._validate_age(age)
        if phone is not None and str(phone).strip() != "":
            current["Phone"] = self._validate_phone(phone)
        if email is not None and str(email).strip() != "":
            current["email"] = self._validate_email(str(email))
        if new_pin is not None and str(new_pin).strip() != "":
            current["Pin"] = self._validate_pin(new_pin)

        accounts[idx] = current
        self.save_accounts(accounts)
        return dict(current)

    def delete_account(self, account_no: str, pin: Any) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        removed = accounts.pop(idx)
        self.save_accounts(accounts)
        return dict(removed)

    def list_public_summaries(self) -> list[dict[str, Any]]:
        """Return account summaries without exposing PINs."""
        accounts = self.load_accounts()
        return [
            {
                "accountNo": a.get("accountNo.", ""),
                "name": a.get("name", ""),
                "age": a.get("age", ""),
                "phone": a.get("Phone", ""),
                "email": a.get("email", ""),
                "balance": int(a.get("balance", 0)),
            }
            for a in accounts
        ]
