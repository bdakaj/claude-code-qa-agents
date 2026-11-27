/**
 * E2E test: Percentage coupons in the cart — SHOP-104
 *
 * Example output of `/at-generator SHOP-104` for the fictional Acme Shop project.
 * It shows the house style the generator follows; it is not runnable on its own
 * (fixtures, page objects and the test environment belong to your framework).
 *
 * Target: new UI
 * Backend endpoints exercised: POST /api/cart/{id}/items, DELETE /api/cart/{id}/items/{lineId},
 *   POST /api/cart/{id}/coupon, DELETE /api/cart/{id}/coupon, POST /api/payments
 * Covers all 10 steps of TC-001 in one browser session against the test environment.
 * Error scenarios mocked: none (expired and minimum-basket errors use real coupons)
 * Manual-only steps: none
 *
 * Run: pnpm --dir e2e test --headed --grep "SHOP-104"
 */

import { expect, test } from "../../fixtures/auth.fixture";
import { NETWORK_TIMEOUT } from "../../constants/timeouts";
import { addProductToCart, emptyCart, openCart } from "../../pages/cart.page";

const SALE_ITEM = "Canvas Tote (sale)"; // €20, was €25
const FULL_PRICE_ITEM = "Cotton Socks"; // €15
const EXTRA_ITEM = "Water Bottle"; // €20

test.setTimeout(180_000);

test("SHOP-104 — percentage coupon end-to-end (all 10 steps)", async ({ authenticatedPage: page }) => {
  const summary = page.getByTestId("cart-summary");
  const discountRow = summary.getByTestId("cart-discount");
  const total = summary.getByTestId("cart-total");
  const couponInput = page.getByTestId("coupon-input");
  const applyButton = page.getByTestId("coupon-apply");
  const couponError = page.getByTestId("coupon-error");

  await test.step("Pre-test: empty the QA customer's cart", async () => {
    await emptyCart(page);
  });

  await test.step("Step 1: Add the sale item and the full-price item", async () => {
    await addProductToCart(page, SALE_ITEM);
    await addProductToCart(page, FULL_PRICE_ITEM);
    await openCart(page);
    await expect(page.getByTestId("cart-line")).toHaveCount(2);
    await expect(summary.getByTestId("cart-subtotal")).toHaveText("€35.00");
  });

  await test.step("Step 2: Apply SAVE10", async () => {
    await couponInput.fill("SAVE10");
    await applyButton.click();
    await expect(discountRow).toHaveText("−€3.50", { timeout: NETWORK_TIMEOUT });
    await expect(total).toHaveText("€31.50");
  });

  await test.step("Step 3: Discount uses the sale price", async () => {
    const saleLine = page.getByTestId("cart-line").filter({ hasText: SALE_ITEM });
    await expect(saleLine.getByTestId("line-discount")).toHaveText("−€2.00");
  });

  await test.step("Step 4: Removing an item recalculates the discount", async () => {
    await page.getByTestId("cart-line").filter({ hasText: FULL_PRICE_ITEM }).getByTestId("line-remove").click();
    await expect(page.getByTestId("cart-line")).toHaveCount(1);
    await expect(discountRow).toHaveText("−€2.00", { timeout: NETWORK_TIMEOUT });
    await expect(total).toHaveText("€18.00");
  });

  await test.step("Step 5: Discount survives a reload", async () => {
    await page.reload();
    await expect(discountRow).toHaveText("−€2.00", { timeout: NETWORK_TIMEOUT });
    await expect(total).toHaveText("€18.00");
  });

  await test.step("Step 6: Removing the coupon clears the discount", async () => {
    await page.getByTestId("coupon-remove").click();
    await expect(discountRow).toBeHidden();
    await expect(total).toHaveText("€20.00");
  });

  await test.step("Step 7: Minimum basket error is formatted as money", async () => {
    await couponInput.fill("SAVE10");
    await applyButton.click();
    await expect(couponError).toHaveText("Minimum basket for this coupon is €25.00");
    await expect(discountRow).toBeHidden();
  });

  await test.step("Step 8: Expired coupon is rejected", async () => {
    await couponInput.fill("OLD5");
    await applyButton.click();
    await expect(couponError).toHaveText("This coupon has expired");
    await expect(discountRow).toBeHidden();
  });

  await test.step("Step 9: Coupon applies once the minimum is reached", async () => {
    await addProductToCart(page, EXTRA_ITEM);
    await openCart(page);
    await couponInput.fill("SAVE10");
    await applyButton.click();
    await expect(discountRow).toHaveText("−€4.00", { timeout: NETWORK_TIMEOUT });
    await expect(couponError).toBeHidden();
  });

  await test.step("Step 10: Payment request amount matches the cart total (Open Question 1)", async () => {
    const cartTotal = (await total.textContent()) ?? "";
    const expectedCents = Math.round(Number(cartTotal.replace(/[^\d.]/g, "")) * 100);
    const paymentRequest = page.waitForRequest(
      (req) => req.url().includes("/api/payments") && req.method() === "POST",
    );
    await page.getByTestId("checkout-button").click();
    await page.getByTestId("place-order").click();
    const body = (await paymentRequest).postDataJSON() as { amount: number };
    expect(body.amount).toBe(expectedCents);
  });
});
