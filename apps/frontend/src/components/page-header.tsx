import type { ReactNode } from 'react'

type PageHeaderProps = {
  title: string
  description: string
  children?: ReactNode
}

export const PageHeader = ({
  title,
  description,
  children,
}: PageHeaderProps) => (
  <div className="mb-6 space-y-1">
    <h2 className="text-2xl font-semibold tracking-tight">{title}</h2>
    <p className="text-muted-foreground">{description}</p>
    {children && <div className="pt-3">{children}</div>}
  </div>
)
