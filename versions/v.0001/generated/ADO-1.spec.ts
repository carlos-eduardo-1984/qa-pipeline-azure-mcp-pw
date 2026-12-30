import { test, expect } from '../fixtures';

test('[ADO-1-TC01] TC-1', async ({ page }) => {
  await page.goto('/large_form');
  await page.getByRole('textbox', { name: 'First name' }).fill('Ana');
  await page.getByRole('textbox', { name: 'Last name' }).fill('Silva');
  await expect(page.getByRole('textbox', { name: 'First name' })).toHaveValue('Ana');
  await expect(page.getByRole('textbox', { name: 'Last name' })).toHaveValue('Silva');
});

test('[ADO-1-TC02] TC-2', async ({ page }) => {
  await page.goto('/large_form');
  await page.locator('input[name="email"]').fill('ana@example.com');
  await page.locator('input[name="password"]').fill('secretpassword');
  await expect(page.locator('input[name="email"]')).toHaveValue('ana@example.com');
  await expect(page.locator('input[name="password"]')).toHaveValue('secretpassword');
});

test('[ADO-1-TC03] TC-3', async ({ page }) => {
  await page.goto('/large_form');
  await page.locator('#experience').fill('8');
  await expect(page.locator('#experience')).toHaveValue('8');
});

test('[ADO-1-TC04] TC-4', async ({ page }) => {
  await page.goto('/large_form');
  await page.getByRole('textbox', { name: 'First name' }).focus();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  await expect(page.locator('input[name="email"]')).toBeFocused();
});

test('[ADO-1-TC05] TC-6', async ({ page }) => {
  await page.goto('/large_form');
  await page.locator('input[name="email"]').fill('test@example.com');
  await expect(page.locator('input[name="email"]')).toHaveValue('test@example.com');
});

test('[ADO-1-TC06] TC-7', async ({ page }) => {
  await page.goto('/large_form');
  await page.getByRole('textbox', { name: 'First name' }).fill('Ana');
  await page.getByRole('button', { name: 'Reset' }).click();
  await expect(page.getByRole('textbox', { name: 'First name' })).toHaveValue('');
});

test('[ADO-1-TC07] TC-8', async ({ page }) => {
  await page.goto('/large_form');
  await page.getByRole('textbox', { name: 'First name' }).fill('Ana');
  await page.reload();
  await expect(page.getByRole('textbox', { name: 'First name' })).toHaveValue('');
});
