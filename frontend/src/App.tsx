import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createTodo, deleteTodo, fetchTodoSchema, fetchTodos, updateTodo } from './api';
import { Todo, TodoJsonSchema } from './types';

const defaultTitleRules = {
  label: 'Task title',
  helper: 'Describe what needs to be done',
  minLength: 1,
  required: true,
};

const App = () => {
  const queryClient = useQueryClient();
  const [title, setTitle] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const schemaQuery = useQuery<TodoJsonSchema>({
    queryKey: ['todo-schema'],
    queryFn: fetchTodoSchema,
  });

  const titleRules = useMemo(() => {
    const schema = schemaQuery.data;
    const property = schema?.properties?.title;
    return {
      label: property?.title ?? defaultTitleRules.label,
      helper: property?.description ?? defaultTitleRules.helper,
      minLength:
        typeof property?.minLength === 'number' ? property.minLength : defaultTitleRules.minLength,
      required: schema?.required?.includes('title') ?? defaultTitleRules.required,
    };
  }, [schemaQuery.data]);

  const todosQuery = useQuery<Todo[]>({
    queryKey: ['todos'],
    queryFn: fetchTodos,
  });

  const createMutation = useMutation<Todo, unknown, { title: string }>({
    mutationFn: createTodo,
    onSuccess: () => {
      setTitle('');
      setFormError(null);
      queryClient.invalidateQueries({ queryKey: ['todos'] });
    },
    onError: (error: unknown) => {
      if (error instanceof Error) {
        setFormError(error.message);
      } else {
        setFormError('Unable to create todo right now.');
      }
    },
  });

  const updateMutation = useMutation<Todo, unknown, { id: string; completed: boolean }>({
    mutationFn: ({ id, completed }) => updateTodo(id, { completed }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['todos'] }),
  });

  const deleteMutation = useMutation<void, unknown, string>({
    mutationFn: deleteTodo,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['todos'] }),
  });

  const validateTitle = useCallback(
    (value: string): string | null => {
      const trimmed = value.trim();
      if (titleRules.required && trimmed.length === 0) {
        return 'A title is required.';
      }
      if (titleRules.minLength && trimmed.length < titleRules.minLength) {
        return `Title must be at least ${titleRules.minLength} characters.`;
      }
      return null;
    },
    [titleRules]
  );

  useEffect(() => {
    if (formError) {
      const error = validateTitle(title);
      if (!error) {
        setFormError(null);
      }
    }
  }, [formError, title, validateTitle]);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const error = validateTitle(title);
    if (error) {
      setFormError(error);
      return;
    }
    createMutation.mutate({ title: title.trim() });
  };

  const handleTitleChange = (value: string) => {
    setTitle(value);
    if (formError) {
      const error = validateTitle(value);
      if (!error) {
        setFormError(null);
      }
    }
  };

  const isLoading = schemaQuery.isLoading || todosQuery.isLoading;

  if (schemaQuery.isError) {
    return (
      <div className="app-shell">
        <main className="panel">
          <h1>Lakehouse TODOs</h1>
          <p className="panel__subtitle">
            We were unable to load the form schema. Please refresh to try again.
          </p>
        </main>
      </div>
    );
  }

  const todos: Todo[] = todosQuery.data ?? [];

  return (
    <div className="app-shell">
      <main className="panel" aria-live="polite">
        <header className="panel__header">
          <h1>Lakehouse TODOs</h1>
          <p className="panel__subtitle">Manage spark-backed tasks with confidence.</p>
        </header>

        <form onSubmit={handleSubmit} aria-label="create-todo" className="todo-form">
          <div className="field">
            <label htmlFor="todo-title" className="field__label">
              {titleRules.label}
            </label>
            <div className="field__control">
              <input
                id="todo-title"
                aria-describedby="todo-title-help todo-title-error"
                aria-invalid={formError ? 'true' : undefined}
                value={title}
                placeholder={titleRules.helper}
                onChange={(event) => handleTitleChange(event.target.value)}
              />
              <button
                type="submit"
                className="button button--primary"
                disabled={createMutation.isPending}
              >
                {createMutation.isPending ? 'Adding…' : 'Add task'}
              </button>
            </div>
            <p id="todo-title-help" className="field__helper">
              {titleRules.helper}
            </p>
            {formError ? (
              <p
                id="todo-title-error"
                className="field__error"
                role="alert"
                aria-live="assertive"
              >
                {formError}
              </p>
            ) : (
              <p id="todo-title-error" className="field__error" aria-hidden="true">
                &nbsp;
              </p>
            )}
          </div>
        </form>

        {isLoading ? (
          <section className="placeholder">
            <p>Loading tasks…</p>
          </section>
        ) : todosQuery.isError ? (
          <section className="placeholder">
            <p>We were unable to load your tasks. Please try again.</p>
          </section>
        ) : todos.length === 0 ? (
          <section className="placeholder">
            <p>No tasks yet. Add your first todo above.</p>
          </section>
        ) : (
          <ul className="todo-list">
            {todos.map((todo) => (
              <li key={todo.id} className="todo-item">
                <label className="todo-item__content">
                  <input
                    type="checkbox"
                    checked={todo.completed}
                    onChange={() =>
                      updateMutation.mutate({ id: todo.id, completed: !todo.completed })
                    }
                  />
                  <span
                    className={
                      todo.completed
                        ? 'todo-item__title todo-item__title--completed'
                        : 'todo-item__title'
                    }
                  >
                    {todo.title}
                  </span>
                </label>
                <button
                  type="button"
                  className="button button--ghost"
                  onClick={() => deleteMutation.mutate(todo.id)}
                  disabled={deleteMutation.isPending && deleteMutation.variables === todo.id}
                  aria-label={`delete-${todo.id}`}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
};

export default App;
