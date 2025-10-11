from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta
from typing import Iterable, List
from uuid import uuid4

from jsonschema import Draft7Validator

from .config import get_settings
from .main import load_customer_schema, resolve_customer_storage
from .models import Customer


FIRST_NAMES = [
    "Alex",
    "Jamie",
    "Jordan",
    "Taylor",
    "Morgan",
    "Riley",
    "Quinn",
    "Casey",
]
LAST_NAMES = [
    "Rivera",
    "Thompson",
    "Nguyen",
    "Patel",
    "Kim",
    "Garcia",
    "Smith",
    "Johnson",
]
CITIES = [
    ("San Francisco", "CA"),
    ("Seattle", "WA"),
    ("Austin", "TX"),
    ("Denver", "CO"),
    ("Chicago", "IL"),
    ("Miami", "FL"),
]
LOYALTY_TIERS = ["bronze", "silver", "gold", "platinum"]
STATUSES = ["pending", "active", "suspended"]
LANGUAGES = ["en", "fr", "es", "de"]
CAMPAIGNS = ["homepage", "referral", "email-spring", "social-retargeting"]


def _random_backup_codes(count: int = 3) -> List[str]:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    codes = []
    for _ in range(count):
        code = "".join(random.choice(alphabet) for _ in range(6))
        codes.append(code)
    return codes


def _random_customer(index: int) -> Customer:
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    city, state = random.choice(CITIES)
    loyalty = random.choice(LOYALTY_TIERS)
    status = random.choices(STATUSES, weights=[0.2, 0.7, 0.1])[0]
    created_at = datetime.utcnow() - timedelta(days=random.randint(0, 90))
    verified_at = (
        created_at + timedelta(days=random.randint(1, 14))
        if status in {"active", "suspended"}
        else None
    )

    base_payload = {
        "id": str(uuid4()),
        "email": f"{first.lower()}.{last.lower()}+{index}@example.com",
        "first_name": first,
        "last_name": last,
        "phone_number": f"+1{random.randint(2000000000, 9899999999)}",
        "preferred_language": random.choice(LANGUAGES),
        "account_security": {
            "password_strength_score": random.randint(2, 4),
            "mfa_enabled": random.choice([True, False]),
            "recovery_email": f"{first.lower()}.{last.lower()}@recovery.example.com",
            "backup_codes": _random_backup_codes(),
        },
        "marketing_preferences": {
            "email": True,
            "sms": random.choice([True, False]),
            "push": random.choice([True, False]),
            "personalised_ads": random.choice([True, False]),
            "product_recommendations": True,
        },
        "addresses": [
            {
                "label": "shipping",
                "street_line1": f"{random.randint(10, 999)} Market Street",
                "street_line2": None,
                "city": city,
                "state": state,
                "postal_code": f"{random.randint(90000, 98999)}",
                "country": "US",
                "is_default": True,
            }
        ],
        "loyalty_tier": loyalty,
        "tags": ["seeded", loyalty],
        "referred_by": random.choice(["campaign", "friend", None]),
        "security_questions": [
            {
                "question": "What is the name of your favourite store?",
                "answer_hint": "Think about your go-to brand.",
            }
        ],
        "newsletter_opt_in": random.choice([True, False]),
        "allow_third_party_offers": random.choice([True, False]),
        "accepted_terms": True,
        "terms_version": "2024-01",
        "metadata": {
            "signup_channel": random.choice(CAMPAIGNS),
            "customer_segment": loyalty,
        },
        "status": status,
        "created_at": created_at,
        "updated_at": None,
        "verified_at": verified_at,
    }
    return Customer.model_validate(base_payload)


def seed_customers(count: int) -> None:
    settings = get_settings()
    schema = load_customer_schema(settings)
    validator = Draft7Validator(schema)
    storage = resolve_customer_storage(settings)

    customers = (_random_customer(idx) for idx in range(count))
    for customer in customers:
        validator.validate(customer.model_dump(mode="json", exclude_none=True))
        storage.upsert_customer(customer)


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic customer profiles.")
    parser.add_argument(
        "--count",
        type=int,
        default=10,
        help="Number of synthetic customers to generate (default: 10).",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)
    seed_customers(args.count)
    print(f"Seeded {args.count} synthetic customer profile(s).")


if __name__ == "__main__":
    main()
