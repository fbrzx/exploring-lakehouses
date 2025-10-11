export interface Todo {
  id: string;
  title: string;
  completed: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface TodoInput {
  title: string;
  completed?: boolean;
}

export interface TodoUpdateInput {
  title?: string;
  completed?: boolean;
}

export interface JsonSchemaProperty {
  title?: string;
  description?: string;
  type?: string;
  minLength?: number;
}

export interface TodoJsonSchema {
  title?: string;
  description?: string;
  type?: string;
  required?: string[];
  properties?: Record<string, JsonSchemaProperty>;
}

export type CustomerStatus = 'pending' | 'active' | 'suspended' | 'closed';
export type LoyaltyTier = 'bronze' | 'silver' | 'gold' | 'platinum';
export type AddressLabel = 'shipping' | 'billing' | 'other';

export interface Address {
  label: AddressLabel;
  street_line1: string;
  street_line2?: string | null;
  city: string;
  state?: string | null;
  postal_code: string;
  country: string;
  is_default: boolean;
}

export interface MarketingPreferences {
  email: boolean;
  sms: boolean;
  push: boolean;
  personalised_ads: boolean;
  product_recommendations: boolean;
}

export interface SecurityQuestion {
  question: string;
  answer_hint?: string | null;
}

export interface AccountSecurity {
  password_strength_score: number;
  mfa_enabled: boolean;
  recovery_email?: string | null;
  backup_codes: string[];
}

export interface Customer {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone_number?: string | null;
  preferred_language: string;
  account_security: AccountSecurity;
  marketing_preferences: MarketingPreferences;
  addresses: Address[];
  loyalty_tier: LoyaltyTier;
  tags: string[];
  referred_by?: string | null;
  security_questions: SecurityQuestion[];
  newsletter_opt_in: boolean;
  allow_third_party_offers: boolean;
  accepted_terms: boolean;
  terms_version: string;
  metadata: Record<string, string | null>;
  status: CustomerStatus;
  created_at: string;
  updated_at?: string | null;
  verified_at?: string | null;
}
