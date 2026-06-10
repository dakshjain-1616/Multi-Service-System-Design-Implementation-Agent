import { useState } from 'react';

interface IdeaInputProps {
  onSubmit: (idea: string) => void;
  loading: boolean;
  initialValue?: string;
}

export default function IdeaInput({ onSubmit, loading, initialValue = '' }: IdeaInputProps) {
  const [idea, setIdea] = useState(initialValue);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (idea.trim()) {
      onSubmit(idea.trim());
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl mx-auto">
      <div className="mb-4">
        <label htmlFor="product-idea" className="block text-lg font-semibold text-gray-700 mb-2">
          Describe your product idea
        </label>
        <textarea
          id="product-idea"
          rows={6}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg shadow-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 text-gray-900 placeholder-gray-400 resize-vertical transition-colors"
          placeholder="e.g., A microservice-based e-commerce platform with user authentication, product catalog, shopping cart, order processing, and payment integration..."
          value={idea}
          onChange={(e) => setIdea(e.target.value)}
          disabled={loading}
        />
      </div>
      <div className="flex justify-center">
        <button
          type="submit"
          disabled={loading || !idea.trim()}
          className="px-8 py-3 bg-primary-600 text-white font-medium rounded-lg shadow hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Generating Design...
            </span>
          ) : (
            'Generate System Design'
          )}
        </button>
      </div>
    </form>
  );
}