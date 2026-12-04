from __future__ import annotations

import hashlib
import hmac
import json
import os
import random
import re
import string
import time
from pathlib import Path
from typing import Any


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data.json"
MAX_DEPOSIT_AMOUNT = 1_000_000

# Security settings
MAX_FAILED_ATTEMPTS = 3        # wrong PINs allowed before the account is locked
LOCKOUT_SECONDS = 5 * 60       # how long a locked account stays locked
PBKDF2_ITERATIONS = 200_000
# Internal bookkeeping fields that must never be returned to the UI
_PRIVATE_FIELDS = ("PinHash", "Pin", "failed_attempts", "locked_until")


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
        # One-time migration: replace legacy plain-text "Pin" values with salted hashes.
        migrated = False
        for acc in data:
            if "Pin" in acc:
                if "PinHash" not in acc:
                    acc["PinHash"] = self._hash_pin(acc["Pin"])
                del acc["Pin"]
                migrated = True
        if migrated:
            self.save_accounts(data)
        return data

    # ── PIN security helpers ────────────────────────────────────────────────
    @staticmethod
    def _hash_pin(pin: Any) -> str:
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", str(pin).encode(), salt, PBKDF2_ITERATIONS
        )
        return f"pbkdf2${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def _verify_pin(stored: str, pin: Any) -> bool:
        try:
            _, iterations, salt_hex, digest_hex = str(stored).split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", str(pin).encode(), bytes.fromhex(salt_hex), int(iterations)
            )
            return hmac.compare_digest(digest.hex(), digest_hex)
        except (ValueError, TypeError):
            return False

    @staticmethod
    def _public(acc: dict[str, Any]) -> dict[str, Any]:
        """Copy of an account without PIN hash or lockout bookkeeping."""
        return {k: v for k, v in acc.items() if k not in _PRIVATE_FIELDS}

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

    def _find_account_index(
        self, accounts: list[dict[str, Any]], account_no: Any, pin: Any
    ) -> int:
        acc_clean = "" if account_no is None else str(account_no).strip()
        if not acc_clean:
            raise BankError("Account number is required.")
        pin_text = "" if pin is None else str(pin).strip()
        try:
            int(pin_text)
        except ValueError as exc:
            raise BankError("PIN must be a 4-digit number.") from exc

        idx = next(
            (i for i, a in enumerate(accounts) if a.get("accountNo.") == acc_clean),
            None,
        )
        if idx is None:
            raise BankError("Invalid account number or PIN.")
        acc = accounts[idx]
        now = time.time()

        locked_until = float(acc.get("locked_until", 0) or 0)
        if locked_until > now:
            minutes = max(1, int((locked_until - now + 59) // 60))
            raise BankError(
                f"Account is locked after too many wrong PIN attempts. "
                f"Try again in {minutes} minute(s)."
            )

        if self._verify_pin(acc.get("PinHash", ""), pin_text):
            if acc.get("failed_attempts") or acc.get("locked_until"):
                acc.pop("failed_attempts", None)
                acc.pop("locked_until", None)
                self.save_accounts(accounts)
            return idx

        failed = int(acc.get("failed_attempts", 0) or 0) + 1
        if failed >= MAX_FAILED_ATTEMPTS:
            acc["failed_attempts"] = 0
            acc["locked_until"] = now + LOCKOUT_SECONDS
            self.save_accounts(accounts)
            raise BankError(
                f"Too many wrong PIN attempts. Account locked for "
                f"{LOCKOUT_SECONDS // 60} minutes."
            )
        acc["failed_attempts"] = failed
        self.save_accounts(accounts)
        remaining = MAX_FAILED_ATTEMPTS - failed
        raise BankError(
            f"Invalid account number or PIN. {remaining} attempt(s) left before lock."
        )

    def authenticate(self, account_no: str, pin: Any) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        return self._public(accounts[idx])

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
            "PinHash": self._hash_pin(self._validate_pin(pin)),
            "accountNo.": self._generate_account_number(existing_numbers),
            "balance": 0,
        }
        accounts.append(record)
        self.save_accounts(accounts)
        return self._public(record)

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
        return self._public(accounts[idx])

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
        return self._public(accounts[idx])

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
            current["PinHash"] = self._hash_pin(self._validate_pin(new_pin))

        accounts[idx] = current
        self.save_accounts(accounts)
        return self._public(current)

    def delete_account(self, account_no: str, pin: Any) -> dict[str, Any]:
        accounts = self.load_accounts()
        idx = self._find_account_index(accounts, account_no, pin)
        removed = accounts.pop(idx)
        self.save_accounts(accounts)
        return self._public(removed)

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