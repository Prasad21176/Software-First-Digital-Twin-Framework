// @vitest-environment jsdom
// End-to-end smoke test against a RUNNING backend (see README):  npm run test:e2e
import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react'
import App from './App.jsx'

const PASSWORD = process.env.E2E_PASSWORD
const run = process.env.E2E_PASSWORD ? describe : describe.skip   // runs only when E2E_PASSWORD is set

run('dashboard end-to-end (needs backend on VITE_API_URL)', () => {
  it('pharmacist can sign in, simulate, and see all tabs render', async () => {
    render(<App />)
    fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'pharmacist' } })
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: PASSWORD } })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))
    await waitFor(() => expect(screen.getByText(/Command Center/i, { selector: 'h1' })).toBeTruthy(), { timeout: 15000 })
    await waitFor(() => expect(screen.getAllByText(/Demo Patient/).length).toBeGreaterThan(0), { timeout: 15000 })

    fireEvent.click(screen.getByRole('button', { name: /Ingestion Simulator/ }))
    fireEvent.click(await screen.findByRole('button', { name: /Trigger normal ingestion/ }))
    await waitFor(() => expect(document.querySelector('.verdict')).toBeTruthy(), { timeout: 15000 })
    expect(document.querySelectorAll('.sensor').length).toBe(5)
    expect(document.querySelectorAll('.sensor svg path').length).toBeGreaterThan(5)   // D3 sparklines drawn
    await waitFor(() => expect(document.querySelectorAll('svg rect').length).toBeGreaterThan(5))  // XAI bars

    fireEvent.click(screen.getByRole('button', { name: /Pharmacokinetics/ }))
    await waitFor(() => expect(document.querySelectorAll('svg path[stroke-width="2.8"]').length).toBeGreaterThanOrEqual(2), { timeout: 15000 })  // one D3 line per drug

    fireEvent.click(screen.getByRole('button', { name: /GI Digital Twin/ }))
    await waitFor(() => expect(screen.getByText(/link budget by segment/i)).toBeTruthy(), { timeout: 15000 })

    fireEvent.click(screen.getByRole('button', { name: /Audit Log/ }))
    fireEvent.click(await screen.findByRole('button', { name: /Verify chain integrity/ }))
    await waitFor(() => expect(screen.getByText(/Chain intact/)).toBeTruthy(), { timeout: 15000 })

    fireEvent.click(screen.getByRole('button', { name: /Privacy & Model/ }))
    await waitFor(() => expect(screen.getByText(/Detector evidence/)).toBeTruthy(), { timeout: 20000 })
    cleanup()
  }, 90000)
})
