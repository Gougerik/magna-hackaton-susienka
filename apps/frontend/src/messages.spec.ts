import en from '../messages/en.json'
import sk from '../messages/sk.json'

const keys = (messages: Record<string, unknown>): string[] =>
  Object.entries(messages).flatMap(([key, value]) =>
    typeof value === 'string'
      ? [key]
      : keys(value as Record<string, unknown>).map(
          (child) => `${key}.${child}`,
        ),
  )

it('has the same message keys in both languages', () => {
  const english = new Set(keys(en))
  const slovak = new Set(keys(sk))

  expect({
    missingInEn: [...slovak].filter((key) => !english.has(key)),
    missingInSk: [...english].filter((key) => !slovak.has(key)),
  }).toEqual({ missingInEn: [], missingInSk: [] })
})
