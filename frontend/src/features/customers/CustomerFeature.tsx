import { useEffect, useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchCustomer, fetchCustomers } from '../../api';
import {
  Address,
  Customer,
  CustomerStatus,
  MarketingPreferences,
} from '../../types';

const statusLabels: Record<CustomerStatus, string> = {
  pending: 'Pending',
  active: 'Active',
  suspended: 'Suspended',
  closed: 'Closed',
};

const formatLabel = (value: string): string =>
  value.charAt(0).toUpperCase() + value.slice(1);

const getPrimaryAddress = (addresses: Address[]): Address | undefined =>
  addresses.find((address) => address.is_default) ?? addresses[0];

const formatMarketingOptIns = (preferences: MarketingPreferences): string[] => {
  const entries: [keyof MarketingPreferences, string][] = [
    ['email', 'Email'],
    ['sms', 'SMS'],
    ['push', 'Push'],
    ['personalised_ads', 'Personalised ads'],
    ['product_recommendations', 'Product recommendations'],
  ];
  return entries.filter(([key]) => preferences[key]).map(([, label]) => label);
};

const CustomerFeature = () => {
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const customersQuery = useQuery<Customer[]>({
    queryKey: ['customers'],
    queryFn: fetchCustomers,
  });

  useEffect(() => {
    if (!selectedId && customersQuery.data && customersQuery.data.length > 0) {
      setSelectedId(customersQuery.data[0].id);
    }
  }, [customersQuery.data, selectedId]);

  const detailQuery = useQuery<Customer>({
    queryKey: ['customer', selectedId],
    queryFn: () => fetchCustomer(selectedId as string),
    enabled: Boolean(selectedId),
  });

  const customers = customersQuery.data ?? [];
  const selected = detailQuery.data ?? null;

  const marketingOptIns = useMemo(
    () => (selected ? formatMarketingOptIns(selected.marketing_preferences) : []),
    [selected]
  );

  const metadataEntries = useMemo(() => {
    if (!selected) {
      return [];
    }
    return Object.entries(selected.metadata ?? {}).filter(([, value]) => value != null);
  }, [selected]);

  const primaryAddress = selected ? getPrimaryAddress(selected.addresses) : undefined;

  return (
    <section className="feature">
      <header className="feature__header">
        <h2>Customer Directory</h2>
        <p className="feature__subtitle">
          Review customer registrations, communication consents, and loyalty insights.
        </p>
      </header>

      {customersQuery.isLoading ? (
        <section className="placeholder">
          <p>Loading customers…</p>
        </section>
      ) : customersQuery.isError ? (
        <section className="placeholder">
          <p>We were unable to load customers. Please try again.</p>
        </section>
      ) : customers.length === 0 ? (
        <section className="placeholder">
          <p>No customer profiles yet. Seed data or register a new customer via the API.</p>
        </section>
      ) : (
        <div className="customer-layout">
          <aside className="customer-list">
            <h3 className="customer-list__title">Profiles</h3>
            <ul role="list">
              {customers.map((customer) => {
                const isActive = customer.id === selectedId;
                return (
                  <li key={customer.id}>
                    <button
                      type="button"
                      className={
                        isActive
                          ? 'customer-list__item customer-list__item--active'
                          : 'customer-list__item'
                      }
                      onClick={() => setSelectedId(customer.id)}
                    >
                      <span className="customer-list__name">
                        {customer.first_name} {customer.last_name}
                      </span>
                      <span className={`customer-status customer-status--${customer.status}`}>
                        {statusLabels[customer.status]}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </aside>

          <section className="customer-detail" aria-live="polite">
            {detailQuery.isLoading ? (
              <div className="placeholder">
                <p>Loading customer details…</p>
              </div>
            ) : detailQuery.isError || !selected ? (
              <div className="placeholder">
                <p>Unable to load the selected customer profile.</p>
              </div>
            ) : (
              <>
                <header className="customer-detail__header">
                  <div>
                    <h3>
                      {selected.first_name} {selected.last_name}
                    </h3>
                    <p className="customer-detail__email">{selected.email}</p>
                  </div>
                  <span className={`customer-status customer-status--${selected.status}`}>
                    {statusLabels[selected.status]}
                  </span>
                </header>

                <dl className="customer-detail__grid">
                  <div>
                    <dt>Status</dt>
                    <dd>{statusLabels[selected.status]}</dd>
                  </div>
                  <div>
                    <dt>Loyalty tier</dt>
                    <dd>{formatLabel(selected.loyalty_tier)}</dd>
                  </div>
                  <div>
                    <dt>Preferred language</dt>
                    <dd>{selected.preferred_language.toUpperCase()}</dd>
                  </div>
                  <div>
                    <dt>Newsletter</dt>
                    <dd>{selected.newsletter_opt_in ? 'Opted in' : 'Opted out'}</dd>
                  </div>
                  <div>
                    <dt>Third-party offers</dt>
                    <dd>{selected.allow_third_party_offers ? 'Allowed' : 'Declined'}</dd>
                  </div>
                  <div>
                    <dt>Verified</dt>
                    <dd>{selected.verified_at ? new Date(selected.verified_at).toLocaleDateString() : 'Not verified'}</dd>
                  </div>
                </dl>

                <section className="customer-detail__section">
                  <h4>Marketing channels</h4>
                  {marketingOptIns.length > 0 ? (
                    <ul className="inline-list">
                      {marketingOptIns.map((label) => (
                        <li key={label}>{label}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="customer-detail__muted">No active marketing consents.</p>
                  )}
                </section>

                <section className="customer-detail__section">
                  <h4>Primary address</h4>
                  {primaryAddress ? (
                    <address>
                      <div>{primaryAddress.street_line1}</div>
                      {primaryAddress.street_line2 ? <div>{primaryAddress.street_line2}</div> : null}
                      <div>
                        {primaryAddress.city}, {primaryAddress.state ?? '--'} {primaryAddress.postal_code}
                      </div>
                      <div>{primaryAddress.country}</div>
                    </address>
                  ) : (
                    <p className="customer-detail__muted">No addresses on file.</p>
                  )}
                </section>

                <section className="customer-detail__section">
                  <h4>Tags</h4>
                  {selected.tags.length > 0 ? (
                    <ul className="inline-list">
                      {selected.tags.map((tag) => (
                        <li key={tag}>{tag}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="customer-detail__muted">No audience tags assigned.</p>
                  )}
                </section>

                <section className="customer-detail__section">
                  <h4>Metadata</h4>
                  {metadataEntries.length > 0 ? (
                    <dl className="metadata-grid">
                      {metadataEntries.map(([key, value]) => (
                        <div key={key}>
                          <dt>{formatLabel(key)}</dt>
                          <dd>{value}</dd>
                        </div>
                      ))}
                    </dl>
                  ) : (
                    <p className="customer-detail__muted">No additional metadata captured.</p>
                  )}
                </section>
              </>
            )}
          </section>
        </div>
      )}
    </section>
  );
};

export default CustomerFeature;
