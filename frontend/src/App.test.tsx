import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import App from './App';

const apiMocks = vi.hoisted(() => ({
  fetchTodoSchema: vi.fn(),
  fetchTodos: vi.fn(),
  createTodo: vi.fn(),
  updateTodo: vi.fn(),
  deleteTodo: vi.fn(),
  fetchCustomers: vi.fn(),
  fetchCustomer: vi.fn(),
}));

vi.mock('./api', () => apiMocks);

describe('App', () => {
  beforeEach(() => {
    Object.values(apiMocks).forEach((mockFn) => mockFn.mockReset());

    apiMocks.fetchTodoSchema.mockResolvedValue({
      required: ['title'],
      properties: {
        title: {
          title: 'Task title',
          description: 'Describe what needs to be done',
          minLength: 1,
        },
      },
    });
    apiMocks.fetchTodos.mockResolvedValue([]);
    apiMocks.createTodo.mockImplementation(({ title }: { title: string }) =>
      Promise.resolve({ id: '1', title, completed: false }),
    );
    apiMocks.updateTodo.mockImplementation(({ id }: { id: string }) =>
      Promise.resolve({ id, title: 'Updated', completed: true }),
    );
    apiMocks.deleteTodo.mockResolvedValue(undefined);
    apiMocks.fetchCustomers.mockResolvedValue([]);
    apiMocks.fetchCustomer.mockResolvedValue({
      id: 'customer-1',
      email: 'mock@example.com',
      first_name: 'Mock',
      last_name: 'User',
      phone_number: null,
      preferred_language: 'en',
      account_security: {
        password_strength_score: 4,
        mfa_enabled: true,
        recovery_email: null,
        backup_codes: [],
      },
      marketing_preferences: {
        email: true,
        sms: false,
        push: false,
        personalised_ads: false,
        product_recommendations: true,
      },
      addresses: [],
      loyalty_tier: 'bronze',
      tags: [],
      referred_by: null,
      security_questions: [],
      newsletter_opt_in: true,
      allow_third_party_offers: false,
      accepted_terms: true,
      terms_version: '2024-01',
      metadata: {},
      status: 'pending',
      created_at: new Date().toISOString(),
      updated_at: null,
      verified_at: null,
    });
  });

  const renderApp = () => {
    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>
    );
  };

  it('submits trimmed todo titles and clears the input', async () => {
    renderApp();

    const input = await screen.findByLabelText('Task title');
    fireEvent.change(input, { target: { value: '  Trimmed todo  ' } });
    const [form] = screen.getAllByRole('form', { name: 'create-todo' });
    fireEvent.submit(form);

    await waitFor(() => expect(apiMocks.createTodo).toHaveBeenCalledTimes(1));
    expect(apiMocks.createTodo).toHaveBeenCalledWith({ title: 'Trimmed todo' });
    await waitFor(() => expect(input).toHaveValue(''));
  });

  it('shows a schema-driven validation message when the title is missing', async () => {
    renderApp();

    const input = await screen.findByLabelText('Task title');
    fireEvent.change(input, { target: { value: '   ' } });
    const [form] = screen.getAllByRole('form', { name: 'create-todo' });
    fireEvent.submit(form);

    expect(await screen.findByText('A title is required.')).toBeInTheDocument();
  });
});
