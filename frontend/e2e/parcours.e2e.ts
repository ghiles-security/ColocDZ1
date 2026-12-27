import { expect, test, type Page } from '@playwright/test';

const PASSWORD = 'Password123!';

async function register(page: Page, name: string, email: string) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Créer un compte' }).click();
  await page.getByLabel('Nom complet').fill(name);
  await page.getByLabel('Adresse email').fill(email);
  await page.getByLabel('Mot de passe').fill(PASSWORD);
  await page.getByRole('button', { name: 'Créer le compte' }).click();
  await expect(page.getByText('Aucun groupe de dépenses actif')).toBeVisible();
}

async function login(page: Page, email: string) {
  await page.getByLabel('Adresse email').fill(email);
  await page.getByLabel('Mot de passe').fill(PASSWORD);
  await page.getByRole('button', { name: 'Se connecter' }).click();
}

const openTab = (page: Page, name: RegExp) =>
  page.locator('aside').getByRole('button', { name }).click();
const logout = (page: Page) => page.getByRole('button', { name: 'Déconnexion' }).first().click();

test('le compte de démonstration affiche les soldes exacts', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /Sara Mansouri/ }).click();
  await expect(page.getByRole('heading', { name: 'Coloc Bab Ezzouar F3' })).toBeVisible();
  await expect(page.getByText('-7 536.46 DZD').first()).toBeVisible();
  await expect(page.getByText(/minimum possible/)).toBeVisible();

  await page.reload();
  await expect(page.getByRole('heading', { name: 'Coloc Bab Ezzouar F3' })).toBeVisible();
});

test('de la dépense partagée au remboursement confirmé', async ({ page }) => {
  page.on('dialog', (dialog) => dialog.accept());
  const id = Date.now();
  const [lina, omar, rym] = ['lina', 'omar', 'rym'].map((name) => `${name}-${id}@example.com`);
  for (const [name, email] of [
    ['Lina Test', lina],
    ['Omar Test', omar],
    ['Rym Test', rym],
  ]) {
    await register(page, name, email);
    if (email !== rym) await logout(page);
  }

  await page.getByRole('button', { name: 'Nouveau groupe' }).first().click();
  await page.getByLabel('Nom du groupe').fill('Coloc E2E');
  await page.getByLabel(/Inviter des membres/).fill(`${lina}, ${omar}`);
  await page.getByRole('button', { name: 'Créer le groupe' }).click();
  await expect(page.getByRole('heading', { name: 'Coloc E2E' })).toBeVisible();

  // 1 000 DA en trois tiers arrondis : 99,99 % doit être accepté.
  await page.getByRole('button', { name: 'Nouvelle dépense' }).click();
  const expense = page.getByRole('dialog');
  await expense.getByLabel('Description').fill('Courses E2E');
  await expense.getByLabel('Montant et devise').fill('1000');
  await expense.getByRole('button', { name: 'Pourcentages (%)' }).click();
  for (const name of ['Lina Test', 'Omar Test', 'Rym Test']) {
    await expense.getByLabel(name).fill('33.33');
  }
  await expect(expense.getByText('99.99 %')).toBeVisible();
  await expense.getByRole('button', { name: 'Enregistrer la dépense' }).click();
  // Le centime restant va à Rym (333,34) : son solde vaut 1000 - 333,34.
  await expect(page.getByText('+666.66 DZD').first()).toBeVisible();

  // Rym corrige la dépense : le formulaire est prérempli, les soldes suivent.
  await openTab(page, /Dépenses/);
  await page.getByRole('button', { name: 'Modifier Courses E2E' }).click();
  const edit = page.getByRole('dialog');
  await expect(edit.getByRole('heading', { name: 'Modifier la dépense' })).toBeVisible();
  await expect(edit.getByLabel('Montant et devise')).toHaveValue('1000.00');
  await expect(edit.getByLabel('Omar Test')).toHaveValue('33.33');
  await edit.getByLabel('Montant et devise').fill('2000');
  await edit.getByRole('button', { name: 'Enregistrer les modifications' }).click();
  await expect(page.getByText('2 000.00 DZD').first()).toBeVisible();
  await page.getByRole('button', { name: 'Modifier Courses E2E' }).click();
  await edit.getByLabel('Montant et devise').fill('1000');
  await edit.getByRole('button', { name: 'Enregistrer les modifications' }).click();
  await expect(edit).toBeHidden();

  // Omar propose son virement : montant prérempli, puis bouton bloqué.
  await logout(page);
  await login(page, omar);
  await page.getByRole('button', { name: 'Enregistrer un règlement' }).click();
  const settlement = page.getByRole('dialog');
  await expect(settlement.getByLabel('Montant (DZD)')).toHaveValue('333.33');
  await settlement.getByLabel('Montant (DZD)').fill('400');
  await settlement.getByRole('button', { name: 'Proposer le règlement' }).click();
  await expect(settlement.getByRole('alert')).toContainText('dépasse le maximum');
  await settlement.getByLabel('Montant (DZD)').fill('333.33');
  await settlement.getByRole('button', { name: 'Proposer le règlement' }).click();
  await expect(page.getByText('PROPOSÉ (en attente)')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Confirmer réception' })).toHaveCount(0);
  await openTab(page, /Vue d'ensemble/);
  await expect(page.getByRole('button', { name: 'Déjà proposé' })).toBeDisabled();

  // Rym confirme la réception : son solde baisse d'autant.
  await logout(page);
  await login(page, rym);
  await openTab(page, /Règlements/);
  await page.getByRole('button', { name: 'Confirmer réception' }).click();
  await expect(page.getByText('CONFIRMÉ (validé)')).toBeVisible();
  await openTab(page, /Vue d'ensemble/);
  await expect(page.getByText('+333.33 DZD').first()).toBeVisible();

  await openTab(page, /^Membres$/);
  await page.getByRole('button', { name: 'Supprimer ce groupe' }).click();
  await expect(page.getByText('Aucun groupe de dépenses actif')).toBeVisible();
});
