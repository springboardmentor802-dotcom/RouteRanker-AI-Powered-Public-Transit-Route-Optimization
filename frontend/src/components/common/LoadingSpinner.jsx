import React from 'react';
import { Loader2 } from 'lucide-react';

export default function LoadingSpinner({ message = 'Loading transit intelligence...' }) {
  return (
    <div className="flex min-h-[300px] flex-col items-center justify-center p-8 text-center">
      <Loader2 className="h-10 w-10 animate-spin text-indigo-500" />
      <p className="mt-4 text-sm font-medium text-slate-400">{message}</p>
    </div>
  );
}

