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
