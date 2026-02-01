/**
 * Skeleton loading state for the map
 * Displayed while the map component is loading
 */

import { Spinner } from '../../components/Spinner';

export function MapSkeleton() {
  return (
    <div className="flex h-screen w-screen items-center justify-center bg-gray-100">
      <div className="flex flex-col items-center gap-4">
        <Spinner size="lg" />
        <p className="text-sm text-gray-600">Loading map...</p>
      </div>
    </div>
  );
}
