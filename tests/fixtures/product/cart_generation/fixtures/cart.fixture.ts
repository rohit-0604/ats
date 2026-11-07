import { test as base, expect } from '@playwright/test';
import { CartPage } from '../pages/cart.page';

export const test = base.extend<{ cart: CartPage }>({
  cart: async ({ page }, use) => {
    const cart = new CartPage(page);
    await cart.open();
    await use(cart);
  },
});
export { expect };
