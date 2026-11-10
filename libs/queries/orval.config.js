// Generates typed fetch functions + TanStack Query hooks from the FastAPI
// contract (D6). Run via `pnpm definitions`; never edit `src/` by hand.
export default {
  magna: {
    input: {
      target: '../../apps/backend/openapi.json',
    },
    output: {
      mode: 'tags-split',
      workspace: './src',
      target: './endpoints',
      schemas: './model',
      indexFiles: true,
      client: 'react-query',
      httpClient: 'fetch',
      clean: true,
      override: {
        query: {
          version: 5,
        },
        // customInstance returns the parsed body and throws ApiError on !ok
        fetch: {
          includeHttpResponseReturnType: false,
        },
        mutator: {
          path: '../custom-instance.ts',
          name: 'customInstance',
        },
      },
    },
  },
}
