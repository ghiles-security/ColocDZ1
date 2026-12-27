/**
 * Le token est gardé dans sessionStorage : il survit au rechargement de la page,
 * mais disparaît à la fermeture de l'onglet.
 */
const KEY = 'colocdz-token';

export function readToken(): string | null {
  try {
    return window.sessionStorage.getItem(KEY);
  } catch {
    return null; // stockage bloqué par le navigateur : la session reste en mémoire
  }
}

export function saveToken(token: string): void {
  try {
    window.sessionStorage.setItem(KEY, token);
  } catch {
    // voir readToken
  }
}

export function clearToken(): void {
  try {
    window.sessionStorage.removeItem(KEY);
  } catch {
    // voir readToken
  }
}
