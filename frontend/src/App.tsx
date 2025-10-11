import { useState } from 'react';
import CustomerFeature from './features/customers/CustomerFeature';
import TodoFeature from './features/todos/TodoFeature';

type FeatureKey = 'todos' | 'customers';

const App = () => {
  const [activeFeature, setActiveFeature] = useState<FeatureKey>('todos');

  return (
    <div className="app-shell">
      <section className="panel">
        <header className="panel__header app-header">
          <div>
            <h1>Lakehouse Workspace</h1>
            <p className="panel__subtitle">
              Switch between operational datasets managed by the Lakehouse.
            </p>
          </div>
          <nav className="feature-nav" aria-label="Feature navigation">
            <button
              type="button"
              className={
                activeFeature === 'todos'
                  ? 'feature-nav__button feature-nav__button--active'
                  : 'feature-nav__button'
              }
              onClick={() => setActiveFeature('todos')}
              aria-pressed={activeFeature === 'todos'}
            >
              TODOs
            </button>
            <button
              type="button"
              className={
                activeFeature === 'customers'
                  ? 'feature-nav__button feature-nav__button--active'
                  : 'feature-nav__button'
              }
              onClick={() => setActiveFeature('customers')}
              aria-pressed={activeFeature === 'customers'}
            >
              Customers
            </button>
          </nav>
        </header>

        {activeFeature === 'todos' ? <TodoFeature /> : <CustomerFeature />}
      </section>
    </div>
  );
};

export default App;
