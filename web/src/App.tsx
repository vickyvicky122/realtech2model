import { Suspense } from 'react';
import { ErrorBoundary } from 'react-error-boundary';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ErrorFallback } from './components/ErrorFallback';
import { Layout } from './components/Layout';
import { MapSkeleton } from './features/map/MapSkeleton';
import { MapContainer } from './features/map/MapContainer';

// Create a client with default options
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 1,
    },
  },
});

function App() {
  return (
    <ErrorBoundary FallbackComponent={ErrorFallback}>
      <QueryClientProvider client={queryClient}>
        <Layout>
          <Suspense fallback={<MapSkeleton />}>
            <MapContainer />
          </Suspense>
        </Layout>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

export default App;
