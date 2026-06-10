import { useState, useEffect, useRef } from 'react';

interface ProgressMessage {
  event: string;
  message: string;
}

interface ProgressStreamProps {
  projectId: number;
  onComplete?: () => void;
}

export default function ProgressStream({ projectId, onComplete }: ProgressStreamProps) {
  const [messages, setMessages] = useState<ProgressMessage[]>([]);
  const [streaming, setStreaming] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const listRef = useRef<HTMLDivElement>(null);

  // Keep a ref to the latest onComplete so the effect never needs to re-run
  // when the callback identity changes (avoids tearing down the EventSource mid-stream).
  const onCompleteRef = useRef(onComplete);
  useEffect(() => {
    onCompleteRef.current = onComplete;
  });

  useEffect(() => {
    const eventSource = new EventSource(`/api/stream/${projectId}`);

    eventSource.addEventListener('connected', () => {
      setMessages((prev) => [...prev, { event: 'status', message: 'Connected to progress stream' }]);
    });

    eventSource.addEventListener('status', (e) => {
      try {
        const data = JSON.parse(e.data);
        setMessages((prev) => [...prev, { event: 'status', message: data.message }]);
      } catch {
        // ignore
      }
    });

    eventSource.addEventListener('progress', (e) => {
      try {
        const data = JSON.parse(e.data);
        setMessages((prev) => [...prev, { event: 'progress', message: data.message }]);
      } catch {
        // ignore
      }
    });

    eventSource.addEventListener('complete', (e) => {
      try {
        const data = JSON.parse(e.data);
        setMessages((prev) => [...prev, { event: 'complete', message: data.message }]);
      } catch {
        // ignore
      }
      setStreaming(false);
      eventSource.close();
      onCompleteRef.current?.();
    });

    let namedErrorHandled = false;

    eventSource.addEventListener('error', (e) => {
      namedErrorHandled = true;
      let msg = 'An error occurred';
      try {
        const data = JSON.parse((e as MessageEvent).data);
        msg = data.message || msg;
      } catch {
        // ignore
      }
      setError(msg);
      setMessages((prev) => [...prev, { event: 'error', message: msg }]);
      setStreaming(false);
      eventSource.close();
    });

    eventSource.onerror = () => {
      if (namedErrorHandled) return;
      setError('Connection lost');
      setStreaming(false);
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [projectId]);

  // Auto-scroll to bottom
  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages]);

  const getIcon = (event: string) => {
    switch (event) {
      case 'status':
        return '🔵';
      case 'progress':
        return '⏳';
      case 'complete':
        return '✅';
      case 'error':
        return '❌';
      default:
        return '•';
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      <h3 className="text-lg font-semibold text-gray-800 mb-3">Generation Progress</h3>

      {/* Status bar */}
      {streaming ? (
        <div className="flex items-center gap-2 mb-3 px-3 py-2 bg-blue-50 text-blue-700 rounded-lg text-sm">
          <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          Processing...
        </div>
      ) : error ? (
        <div className="mb-3 px-3 py-2 bg-red-50 text-red-700 rounded-lg text-sm">Failed — {error}</div>
      ) : (
        <div className="mb-3 px-3 py-2 bg-green-50 text-green-700 rounded-lg text-sm">Complete</div>
      )}

      {/* Message log */}
      <div
        ref={listRef}
        className="bg-gray-900 text-gray-100 rounded-lg p-4 max-h-80 overflow-y-auto font-mono text-sm space-y-1"
      >
        {messages.length === 0 ? (
          <span className="text-gray-500">Waiting for progress updates...</span>
        ) : (
          messages.map((msg, idx) => (
            <div key={idx} className="flex gap-2">
              <span>{getIcon(msg.event)}</span>
              <span>{msg.message}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}