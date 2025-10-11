import axios from 'axios';
import {
  Customer,
  Todo,
  TodoInput,
  TodoJsonSchema,
  TodoUpdateInput,
} from './types';

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
});

export const fetchTodos = async (): Promise<Todo[]> => {
  const { data } = await client.get<Todo[]>('/todos');
  return data;
};

export const fetchTodoSchema = async (): Promise<TodoJsonSchema> => {
  const { data } = await client.get<TodoJsonSchema>('/schemas/todo');
  return data;
};

export const createTodo = async (payload: TodoInput): Promise<Todo> => {
  const { data } = await client.post<Todo>('/todos', payload);
  return data;
};

export const updateTodo = async (id: string, payload: TodoUpdateInput): Promise<Todo> => {
  const { data } = await client.put<Todo>(`/todos/${id}`, payload);
  return data;
};

export const deleteTodo = async (id: string): Promise<void> => {
  await client.delete(`/todos/${id}`);
};

export const fetchCustomers = async (): Promise<Customer[]> => {
  const { data } = await client.get<Customer[]>('/customers');
  return data;
};

export const fetchCustomer = async (id: string): Promise<Customer> => {
  const { data } = await client.get<Customer>(`/customers/${id}`);
  return data;
};
