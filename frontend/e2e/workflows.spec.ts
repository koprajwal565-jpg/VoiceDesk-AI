import { test, expect } from '@playwright/test'

test('registration, customer, analytics, handoffs and logout against real APIs', async ({ page, request }) => {
  const run = Date.now()
  const email = `e2e-${run}@example.com`
  const password = 'a-long-and-secure-passphrase'

  await page.goto('/signup')
  await page.getByLabel('Your name').fill('E2E Workspace Owner')
  await page.getByLabel('Business name').fill(`E2E Clinic ${run}`)
  await page.getByLabel('Work email').fill(email)
  await page.getByLabel('Industry').selectOption('Healthcare')
  await page.locator('input[name="password"]').fill(password)
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL(/\/app$/)

  await page.goto('/app/customers')
  await page.getByRole('button', { name: 'Add customer' }).first().click()
  await page.getByRole('textbox', { name: 'Name', exact: true }).fill('E2E Customer')
  await page.getByRole('textbox', { name: 'Phone', exact: true }).fill('+1 555 0100')
  await page.getByRole('textbox', { name: 'Email', exact: true }).fill(`customer-${run}@example.com`)
  await page.getByRole('textbox', { name: 'Notes', exact: true }).fill('Created by Playwright')
  await page.getByRole('dialog').getByRole('button', { name: 'Add customer', exact: true }).click()
  await expect(page.getByText('E2E Customer')).toBeVisible()
  await page.getByRole('button', { name: 'Edit E2E Customer' }).click()
  await page.getByLabel('Name').fill('E2E Customer Updated')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByText('E2E Customer Updated')).toBeVisible()

  await page.goto('/app/analytics')
  await expect(page.getByText('Customers')).toBeVisible()

  await page.goto('/app/handoffs')
  await expect(page.getByRole('heading', { name: 'Human handoffs' })).toBeVisible()
  await expect(page.getByText('No handoff requests')).toBeVisible()

  await page.goto('/app')
  await page.getByLabel('Open account menu').click()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page).toHaveURL(/\/login$/)

  await page.getByLabel('Email address').fill(email)
  await page.locator('input[name="password"]').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/app$/)

  const login = await request.post('http://127.0.0.1:8000/api/v1/auth/login', {
    data: { email, password },
  })
  expect(login.ok()).toBeTruthy()
  const token = (await login.json()).access_token as string

  const customer = await request.post('http://127.0.0.1:8000/api/v1/customers', {
    headers: { Authorization: `Bearer ${token}` },
    data: { name: 'API Handoff Customer', phone: '+1 555 0101', email: null, notes: null },
  })
  expect(customer.status()).toBe(201)
  const customerId = (await customer.json()).id as string

  const handoff = await request.post('http://127.0.0.1:8000/api/v1/handoffs', {
    headers: { Authorization: `Bearer ${token}` },
    data: {
      subject: 'Playwright handoff',
      reason: 'A customer requested staff assistance.',
      priority: 'high',
      customer_id: customerId,
    },
  })
  expect(handoff.status()).toBe(201)
  const staff = await request.post('http://127.0.0.1:8000/api/v1/handoffs/staff', {
    headers: { Authorization: `Bearer ${token}` },
    data: { name: 'E2E Staff', email: `staff-${run}@example.com`, role: 'coordinator' },
  })
  expect(staff.status()).toBe(201)
  const staffId = (await staff.json()).id as string

  await page.goto('/app/handoffs')
  await expect(page.getByRole('heading', { name: 'Playwright handoff', exact: true })).toBeVisible()
  await page.getByLabel('Assign staff').selectOption(staffId)
  await expect(page.getByLabel('Change status')).toHaveValue('assigned')
  await page.getByRole('button', { name: 'Resolve', exact: true }).click()
  await expect(page.getByLabel('Change status')).toHaveValue('resolved')
})
