import { useState } from 'react'

import { useUploadPlan } from '@magna/queries'
import { Button } from '@magna/ui/components/button'
import { Input } from '@magna/ui/components/input'
import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { useTranslations } from 'use-intl'

export const PlanUpload = () => {
  const [file, setFile] = useState<File>()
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
    <div className="mb-6 flex flex-wrap items-end gap-2">
      <label className="space-y-1 text-sm">
        <span>{t('label')}</span>
        <Input
          accept=".xlsx"
          disabled={upload.isPending}
          onChange={(event) => setFile(event.currentTarget.files?.[0])}
          type="file"
        />
      </label>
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
