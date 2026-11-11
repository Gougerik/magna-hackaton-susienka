import { type FormEvent, useEffect, useRef, useState } from 'react'

import { type ChatMessage, type ToolCallRecord, useChat } from '@magna/queries'
import { ApiError } from '@magna/queries/custom-instance'
import { Button } from '@magna/ui/components/button'
import { Card, CardContent } from '@magna/ui/components/card'
import { Input } from '@magna/ui/components/input'
import { cn } from '@magna/ui/lib/utils'
import { Loader2Icon, SendIcon } from 'lucide-react'
import { useTranslations } from 'use-intl'

import { ToolCallList } from '@/components/tool-call-list'
import { useCopilotLocale } from '@/lib/locale'

type Message = ChatMessage & { toolCalls?: ToolCallRecord[] }

const SUGGESTIONS = ['g4Critical', 'jph60', 'amrDelay'] as const

export const CopilotChat = () => {
  const t = useTranslations('copilot')
  const { locale } = useCopilotLocale()
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const endRef = useRef<HTMLDivElement>(null)
  const chat = useChat({ mutation: { meta: { skipErrorToast: true } } })

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: 'smooth', block: 'end' })
  }, [messages.length, chat.isPending])

  const send = (text: string) => {
    const message = text.trim()

    if (!message || chat.isPending) return

    const history = messages.map(({ role, content }) => ({ role, content }))

    setMessages((current) => [...current, { role: 'user', content: message }])
    setDraft('')
    chat.mutate(
      { data: { message, history, locale } },
      {
        onSuccess: (response) =>
          setMessages((current) => [
            ...current,
            {
              role: 'assistant',
              content: response.answer,
              toolCalls: response.tool_calls,
            },
          ]),
      },
    )
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    send(draft)
  }

  const offline = chat.error instanceof ApiError && chat.error.status === 503

  return (
    <Card className="flex min-h-[28rem] flex-col">
      <CardContent className="flex flex-1 flex-col gap-4">
        <div aria-live="polite" className="flex-1 space-y-3" role="log">
          {messages.length === 0 && (
            <div className="space-y-1 py-6 text-center">
              <p className="font-medium">{t('emptyTitle')}</p>
              <p className="text-sm text-muted-foreground">{t('emptyHint')}</p>
            </div>
          )}
          {messages.map((message, index) => (
            <div
              className={cn(
                'flex',
                message.role === 'user' ? 'justify-end' : 'justify-start',
              )}
              key={index}
            >
              <div
                className={cn(
                  'max-w-[85%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap',
                  message.role === 'user'
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted',
                )}
              >
                <span className="sr-only">
                  {message.role === 'user' ? t('you') : t('assistant')}
                </span>
                {message.content}
                {message.toolCalls && (
                  <ToolCallList toolCalls={message.toolCalls} />
                )}
              </div>
            </div>
          ))}
          {chat.isPending && (
            <p
              className="flex items-center gap-2 text-sm text-muted-foreground"
              role="status"
            >
              <Loader2Icon className="size-4 animate-spin" />
              {t('thinking')}
            </p>
          )}
          {chat.isError && (
            <div
              className="rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm"
              role="alert"
            >
              <p className="font-medium">
                {offline ? t('offlineTitle') : t('errorTitle')}
              </p>
              <p className="text-muted-foreground">
                {offline ? t('offlineDescription') : t('errorDescription')}
              </p>
            </div>
          )}
          <div ref={endRef} />
        </div>

        <div className="space-y-2">
          <p className="text-xs font-medium text-muted-foreground">
            {t('suggestionsLabel')}
          </p>
          <div className="flex flex-wrap gap-2">
            {SUGGESTIONS.map((key) => (
              <Button
                disabled={chat.isPending}
                key={key}
                onClick={() => send(t(`suggestions.${key}`))}
                size="sm"
                variant="secondary"
              >
                {t(`suggestions.${key}`)}
              </Button>
            ))}
          </div>
        </div>

        <form className="flex gap-2" onSubmit={handleSubmit}>
          <Input
            aria-label={t('inputLabel')}
            disabled={chat.isPending}
            onChange={(event) => setDraft(event.target.value)}
            placeholder={t('inputPlaceholder')}
            value={draft}
          />
          <Button disabled={chat.isPending || !draft.trim()} type="submit">
            <SendIcon />
            {t('send')}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
