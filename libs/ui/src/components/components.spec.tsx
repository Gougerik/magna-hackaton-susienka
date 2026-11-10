import { render, screen } from '@testing-library/react'

import { cn } from '../lib/utils'
import { Badge } from './badge'
import { Button } from './button'
import { Card, CardContent, CardHeader, CardTitle } from './card'

describe('ui primitives', () => {
  it('merges conflicting tailwind classes', () => {
    expect(cn('px-2 text-sm', 'px-4')).toBe('text-sm px-4')
  })

  it('renders button variants with theme classes', () => {
    render(<Button variant="destructive">{'Delete'}</Button>)

    const button = screen.getByRole('button', { name: 'Delete' })

    expect(button.className).toContain('bg-destructive')
  })

  it('renders card and badge content', () => {
    render(
      <Card>
        <CardHeader>
          <CardTitle>{'Stacks'}</CardTitle>
        </CardHeader>
        <CardContent>
          <Badge>{'42'}</Badge>
        </CardContent>
      </Card>,
    )

    expect(screen.getByText('Stacks')).toBeTruthy()
    expect(screen.getByText('42').getAttribute('data-slot')).toBe('badge')
  })
})
