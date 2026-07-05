import { RouterProvider } from 'react-router'
import { QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/contexts/AuthContext.tsx'
import { ErrorBoundary } from '@/components/ui/ErrorBoundary.tsx'
import { queryClient } from '@/lib/queryClient.ts'
import { router } from '@/routes/index.tsx'

function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <RouterProvider router={router} />
        </AuthProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  )
}

export default App
