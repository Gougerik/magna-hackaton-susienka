import { useId, useRef, useState } from 'react'

import { useUploadPlan } from '@magna/queries'
import { Button } from '@magna/ui/components/button'
import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { useTranslations } from 'use-intl'

export const PlanUpload = () => {
  const [file, setFile] = useState<File>()
  const input = useRef<HTMLInputElement>(null)
  const inputId = useId()
  const queryClient = useQueryClient()
  const t = useTranslations('planUpload')
  const upload = useUploadPlan({
    mutation: {
      meta: { showServerDetail: true },
      onSuccess: (result) => {
        toast.success(
          t('success', {
            variants: result.variants.join(', '),
            slots: result.slots,
            quantity: result.total_qty,
          }),
          {
            description: result.warnings.length ? (
              <ul>
                {result.warnings.map((warning, index) => (
                  <li key={`${index}-${warning}`}>{warning}</li>
                ))}
              </ul>
            ) : undefined,
          },
        )

        return queryClient.invalidateQueries()
      },
    },
  })

  return (
    <div className="flex flex-wrap items-end gap-2">
      <div className="space-y-1 text-sm">
        {/* Native file input text follows the browser language – hidden, own button. */}
        <label htmlFor={inputId}>{t('label')}</label>
        <input
          accept=".xlsx"
          className="sr-only"
          disabled={upload.isPending}
          id={inputId}
          onChange={(event) => setFile(event.currentTarget.files?.[0])}
          ref={input}
          type="file"
        />
        <div className="flex items-center gap-2">
          <Button
            disabled={upload.isPending}
            onClick={() => input.current?.click()}
            type="button"
            variant="secondary"
          >
            {t('choose')}
          </Button>
          {/* Fixed width so a long file name does not move the upload button. */}
          <span
            className="w-48 truncate text-muted-foreground"
            title={file?.name}
          >
            {file?.name ?? t('noFile')}
          </span>
        </div>
      </div>
      <Button
        disabled={!file || upload.isPending}
        onClick={() => file && upload.mutate({ data: { file } })}
        type="button"
      >
        {t(upload.isPending ? 'pending' : 'submit')}
      </Button>
    </div>
  )
}
