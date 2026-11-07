import type { Locator, Page } from '@playwright/test';

export class CartPage {
  readonly quantity: Locator;
  readonly subtotalCents: Locator;
  readonly validation: Locator;

  constructor(private readonly page: Page) {
    this.quantity = page.getByRole('spinbutton', { name: 'Quantity', exact: true });
    this.subtotalCents = page.getByTestId('cart-subtotal-cents');
    this.validation = page.getByRole('alert');
  }

  async open(): Promise<void> {
    await this.page.goto('/cart');
  }

  async setQuantity(quantity: number): Promise<void> {
    await this.quantity.fill(String(quantity));
    await this.page.getByRole('button', { name: 'Update cart', exact: true }).click();
  }
}
