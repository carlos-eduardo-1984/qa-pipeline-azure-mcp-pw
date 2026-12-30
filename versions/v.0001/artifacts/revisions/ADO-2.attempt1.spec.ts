import { test, expect } from '../fixtures';

test('[ADO-2-TC01] TC-01-API Answers check', async ({ request }) => {
  const response = await request.get('/comments', {
    headers: { Accept: 'application/json' },
  });
  expect(response.status()).toBe(200);
  const data = await response.json();
  expect(Array.isArray(data)).toBe(true);
});

test('[ADO-2-TC02] TC-02-API Comment check', async ({ request }) => {
  const response = await request.get('/comments');
  const comments = await response.json();
  const firstComment = comments[0];
  expect(firstComment).toHaveProperty('postId');
  expect(firstComment).toHaveProperty('id');
  expect(firstComment).toHaveProperty('name');
  expect(firstComment).toHaveProperty('email');
  expect(firstComment).toHaveProperty('body');
});

test('[ADO-2-TC03] TC-03-API Found person', async ({ request }) => {
  const response = await request.get('/comments');
  const comments = await response.json();
  const found = comments.some((c: any) => c.email === 'Nikita@garfield.biz');
  expect(found).toBe(true);
});

test('[ADO-2-TC04] TC-04-API List creation', async ({ request }) => {
  const response = await request.get('/comments');
  const comments = await response.json();
  expect(comments.length).toBe(500);
});

test('[ADO-2-TC05] TC-05-API Unknow not listed', async ({ request }) => {
  const response = await request.get('/comments');
  const comments = await response.json();
  expect(comments.length > 0).toBe(true);
  const found = comments.some((c: any) => c.email === 'naoexiste@teste.com');
  expect(found).toBe(false);
});

test('[ADO-2-TC06] TC-06-API Search emails', async ({ request }) => {
  const response = await request.get('/comments');
  const comments = await response.json();
  expect(comments.length > 0).toBe(true);
  const found = comments.some((c: any) => c.email === 'nikita@garfield.biz');
  expect(found).toBe(false);
});
