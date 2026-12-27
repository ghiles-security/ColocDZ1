import { AuthScreen } from './components/AuthScreen.tsx';
import { ErrorBoundary } from './components/ErrorBoundary.tsx';
import { Workspace } from './components/workspace/Workspace.tsx';
import { AuthProvider, useAuth } from './contexts/AuthContext.tsx';
import { GroupProvider } from './contexts/GroupContext.tsx';
import { PreferencesProvider } from './contexts/PreferencesContext.tsx';
import { ToastProvider } from './contexts/ToastContext.tsx';
import { useServerWaking } from './hooks/useServerWaking.ts';

export default function App() {
  return (
    <ErrorBoundary>
      <PreferencesProvider>
        <ToastProvider>
          <AuthProvider>
            <Screen />
          </AuthProvider>
        </ToastProvider>
      </PreferencesProvider>
    </ErrorBoundary>
  );
}

/** Connexion ou espace de travail, selon la session. */
function Screen() {
  const { user, restoring } = useAuth();
  const isServerWaking = useServerWaking();

  if (!user) return <AuthScreen isServerWaking={isServerWaking} restoring={restoring} />;
  return (
    <GroupProvider key={user.id}>
      <Workspace isServerWaking={isServerWaking} />
    </GroupProvider>
  );
}
