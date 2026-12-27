import { Component, type ReactNode } from 'react';

interface State {
  failed: boolean;
}

/** Dernier filet : un bug d'affichage montre un message, jamais un écran blanc. */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div
        role="alert"
        className="min-h-screen flex flex-col items-center justify-center gap-4 p-6 text-center"
      >
        <h1 className="font-display text-xl font-bold">Un problème d’affichage est survenu</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Vos données sont enregistrées sur le serveur. Rechargez la page pour continuer.
        </p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="px-4 py-2 text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 rounded-xl"
        >
          Recharger
        </button>
      </div>
    );
  }
}
