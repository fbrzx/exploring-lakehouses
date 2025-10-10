import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import App from './App';

const createTodoMock = vi.fn(({ title }: { title: string }) =>
  Promise.resolve({ id: '1', title, completed: false })
);

vi.mock('./api', () => ({
  fetchTodoSchema: vi.fn(() =>
    Promise.resolve({
      required: ['title'],
      properties: {
        title: {
          title: 'Task title',
          description: 'Describe what needs to be done',
          minLength: 1,
        },
      },
    })
  ),
  fetchTodos: vi.fn(() => Promise.resolve([])),
  createTodo: createTodoMock,
  updateTodo: vi.fn(({ id }: { id: string }) =>
    Promise.resolve({ id, title: 'Updated', completed: true })
  ),
  deleteTodo: vi.fn(() => Promise.resolve()),
}));

describe('App', () => {
  beforeEach(() => {
    createTodoMock.mockClear();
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
    fireEvent.submit(screen.getByLabelText('create-todo'));

    await waitFor(() => expect(createTodoMock).toHaveBeenCalledTimes(1));
    expect(createTodoMock).toHaveBeenCalledWith({ title: 'Trimmed todo' });
    await waitFor(() => expect(input).toHaveValue(''));
  });

  it('shows a schema-driven validation message when the title is missing', async () => {
    renderApp();

    const input = await screen.findByLabelText('Task title');
    fireEvent.change(input, { target: { value: '   ' } });
    fireEvent.submit(screen.getByLabelText('create-todo'));

    expect(await screen.findByText('A title is required.')).toBeInTheDocument();
  });
});
