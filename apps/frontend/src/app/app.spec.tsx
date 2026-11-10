import { render, screen } from '@testing-library/react'

import App from '@/app/app'

describe('App', () => {
  it('renders the app title', () => {
    render(<App />)
    expect(
      screen.getByRole('heading', { name: 'Intelligent logistic supermarket' }),
    ).toBeTruthy()
  })
})
