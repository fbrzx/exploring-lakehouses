from __future__ import annotations

from datetime import date, datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, constr, model_validator


class TodoBase(BaseModel):
    title: str = Field(..., min_length=1)
    completed: bool = False


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    completed: Optional[bool] = None

    def model_post_init(self, __context: object) -> None:
        if self.title is None and self.completed is None:
            raise ValueError("At least one field must be provided for update")


class Todo(TodoBase):
    id: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"json_encoders": {datetime: lambda value: value.isoformat()}}

Name = constr(min_length=1, max_length=50)
PhoneNumber = constr(pattern=r"^\+?[0-9\-\s]{7,20}$")
PostalCode = constr(min_length=3, max_length=16)
LanguageCode = constr(min_length=2, max_length=5)
Tag = constr(min_length=1, max_length=30)


class Address(BaseModel):
    label: Literal["shipping", "billing", "other"] = "shipping"
    street_line1: str = Field(..., min_length=1, title="Address line 1")
    street_line2: Optional[str] = Field(default=None, title="Address line 2")
    city: str = Field(..., min_length=1)
    state: Optional[str] = Field(default=None, min_length=2, max_length=60)
    postal_code: PostalCode
    country: constr(min_length=2, max_length=2) = Field(
        ..., description="ISO 3166-1 alpha-2 country code"
    )
    is_default: bool = False


class MarketingPreferences(BaseModel):
    email: bool = True
    sms: bool = False
    push: bool = False
    personalised_ads: bool = False
    product_recommendations: bool = True


class SecurityQuestion(BaseModel):
    question: str = Field(..., min_length=8, max_length=255)
    answer_hint: Optional[str] = Field(
        default=None,
        description=(
            "Helper text that allows the customer to remember their answer without "
            "storing it directly."
        ),
        max_length=255,
    )


class AccountSecurity(BaseModel):
    password_strength_score: int = Field(..., ge=0, le=4)
    mfa_enabled: bool = False
    recovery_email: Optional[EmailStr] = None
    backup_codes: List[constr(min_length=6, max_length=12)] = Field(
        default_factory=list, max_items=5
    )


class CustomerBase(BaseModel):
    email: EmailStr
    first_name: Name
    last_name: Name
    phone_number: Optional[PhoneNumber] = None
    date_of_birth: Optional[date] = Field(
        default=None,
        description="Used to offer birthday rewards and verify age restrictions.",
    )
    preferred_language: LanguageCode = Field(
        default="en", description="Two-to-five character language code."
    )
    account_security: AccountSecurity = Field(
        ...,
        description="Security preferences captured during registration.",
    )
    marketing_preferences: MarketingPreferences = Field(
        default_factory=MarketingPreferences,
        description="Stores communication consents provided by the customer.",
    )
    addresses: List[Address] = Field(
        ...,
        min_items=1,
        description="At least one address is required to complete registration.",
    )
    loyalty_tier: Literal["bronze", "silver", "gold", "platinum"] = "bronze"
    tags: List[Tag] = Field(default_factory=list, max_items=12)
    referred_by: Optional[str] = Field(
        default=None, description="Identifier for the referrer campaign or friend."
    )
    security_questions: List[SecurityQuestion] = Field(
        default_factory=list,
        max_items=3,
        description="Optional questions that help verify customer identity.",
    )
    newsletter_opt_in: bool = True
    allow_third_party_offers: bool = False
    accepted_terms: bool = True
    terms_version: str = Field(
        default="2024-01",
        description=(
            "Version identifier for the terms of service the customer accepted."
        ),
    )
    metadata: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Arbitrary key/value metadata captured during onboarding.",
    )


class CustomerCreate(CustomerBase):
    @model_validator(mode="after")
    def _validate_accept_terms(self) -> "CustomerCreate":
        if not self.accepted_terms:
            raise ValueError("accepted_terms must be true to create a customer profile")
        return self


class CustomerUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[Name] = None
    last_name: Optional[Name] = None
    phone_number: Optional[PhoneNumber] = None
    date_of_birth: Optional[date] = None
    preferred_language: Optional[LanguageCode] = None
    account_security: Optional[AccountSecurity] = None
    marketing_preferences: Optional[MarketingPreferences] = None
    addresses: Optional[List[Address]] = Field(default=None, min_items=1)
    loyalty_tier: Optional[Literal["bronze", "silver", "gold", "platinum"]] = None
    tags: Optional[List[Tag]] = Field(default=None, max_items=12)
    referred_by: Optional[str] = None
    security_questions: Optional[List[SecurityQuestion]] = Field(
        default=None, max_items=3
    )
    newsletter_opt_in: Optional[bool] = None
    allow_third_party_offers: Optional[bool] = None
    metadata: Optional[Dict[str, Optional[str]]] = None
    status: Optional[Literal["pending", "active", "suspended", "closed"]] = None
    verified_at: Optional[datetime] = None
    accepted_terms: Optional[bool] = None
    terms_version: Optional[str] = None

    def model_post_init(self, __context: object) -> None:
        values = self.model_dump(exclude_unset=True)
        if not values:
            raise ValueError("At least one field must be provided for update")


class Customer(CustomerBase):
    id: str
    status: Literal["pending", "active", "suspended", "closed"] = "pending"
    created_at: datetime
    updated_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None

    model_config = {"json_encoders": {datetime: lambda value: value.isoformat()}}
