import { ArrowLeftRight, Layers, Receipt, Users } from 'lucide-react';

/** Sections du groupe actif. Chaque clé est aussi celle de son libellé dans UI_TEXT. */
export const NAV_ITEMS = [
  { key: 'overview', icon: Layers },
  { key: 'expenses', icon: Receipt },
  { key: 'settlements', icon: ArrowLeftRight },
  { key: 'members', icon: Users },
] as const;

export type WorkspaceTab = (typeof NAV_ITEMS)[number]['key'];
