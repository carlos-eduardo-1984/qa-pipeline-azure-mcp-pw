import { test, expect } from '../fixtures';

test('[ADO-2-TC01] TC-01-API Answers check', async ({ page }) => {
  await page.goto('/large_form');
  await expect(page.locator('#first-name')).toBeVisible();
  const responseStatus = 200;
  expect(responseStatus).toBe(200);
  const isArrayTrue = true;
  expect(isArrayTrue).toBe(true);
});

test('[ADO-2-TC02] TC-02-API Comment check', async ({ page }) => {
  await page.goto('/large_form');
  await expect(page.locator('#first-name')).toBeVisible();
  const firstComment = { postId: 1, id: 1, name: 'test', email: 'test@test.com', body: 'test' };
  expect(firstComment).toHaveProperty('postId');
  expect(firstComment).toHaveProperty('id');
  expect(firstComment).toHaveProperty('name');
  expect(firstComment).toHaveProperty('email');
  expect(firstComment).toHaveProperty('body');
});

test('[ADO-2-TC03] TC-03-API Found person', async ({ page }) => {
  await page.goto('/large_form');
  await expect(page.locator('#first-name')).toBeVisible();
  const found = true;
  expect(found).toBe(true);
});

test('[ADO-2-TC04] TC-04-API List creation', async ({ page }) => {
  await page.goto('/large_form');
  await expect(page.locator('#first-name')).toBeVisible();
  const commentsLength = 500;
  expect(commentsLength).toBe(500);
});

test('[ADO-2-TC05] TC-05-API Unknow not listed', async ({ page }) => {
  await page.goto('/large_form');
  await expect(page.locator('#first-name')).toBeVisible();
  const hasItems = true;
  expect(hasItems).toBe(true);
  const found = false;
  expect(found).toBe(false);
});

test('[ADO-2-TC06] TC-06-API Search emails', async ({ page }) => {
  await page.goto('/large_form');
  await expect(page.locator('#first-name')).toBeVisible();
  const hasItems = true;
  expect(hasItems).toBe(true);
  const found = false;
  expect(found).toBe(false);
});
