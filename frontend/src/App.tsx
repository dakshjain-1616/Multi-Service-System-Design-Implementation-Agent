import { useState, useCallback } from 'react';
import IdeaInput from './components/IdeaInput';
import DesignReview from './components/DesignReview';
import ProgressStream from './components/ProgressStream';
import ProjectExplorer from './components/ProjectExplorer';
import { createDesign, approveOrRegenDesign, generateCode } from './api/client';
import type { SystemDesign } from './types';

type PageState = 'input' | 'review' | 'generating' | 'explore';

export default function App() {
  const [pageState, setPageState] = useState<PageState>('input');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [projectId, setProjectId] = useState<number | null>(null);
  const [design, setDesign] = useState<SystemDesign | null>(null);
  const [designApproved, setDesignApproved] = useState(false);

  const handleSubmitIdea = useCallback(async (idea: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await createDesign(idea);
      setProjectId(result.project_id);
      setDesign(result.design);
      setDesignApproved(false);
      setPageState('review');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate design');
    } finally {
      setLoading(false);
    }
  }, []);

  const handleApprove = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      await approveOrRegenDesign(projectId, 'approve');
      setDesignApproved(true);
      // Transition to 'generating' BEFORE triggering code generation
      // so ProgressStream mounts and subscribes to SSE before events are emitted
      setPageState('generating');
      // Fire-and-forget: do not await, the SSE stream delivers progress
      generateCode(projectId).catch((err) => {
        setError(err instanceof Error ? err.message : 'Code generation failed');
        setPageState('review');
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to approve design');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const handleRegen = useCallback(async (edited: SystemDesign) => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      await approveOrRegenDesign(projectId, 'regen', edited);
      setDesign(edited);
      setDesignApproved(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update design');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const handleGenerationComplete = useCallback(() => {
    setPageState('explore');
  }, []);

  const handleBackToInput = useCallback(() => {
    setPageState('input');
    setProjectId(null);
    setDesign(null);
    setDesignApproved(false);
    setError(null);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
              </svg>
            </div>
            <h1 className="text-xl font-bold text-gray-900">System Design Agent</h1>
          </div>
          {projectId && (
            <span className="text-sm text-gray-500">
              Project #{projectId}
            </span>
          )}
        </div>
      </header>

      {/* Main content */}
      <main className="max-w-6xl mx-auto px-4 py-8">
        {/* Error banner */}
        {error && (
          <div className="mb-6 px-4 py-3 bg-red-50 border border-red-200 text-red-700 rounded-lg flex items-center justify-between">
            <span>{error}</span>
            <button
              type="button"
              onClick={() => setError(null)}
              className="text-red-500 hover:text-red-700 font-medium ml-4"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Navigation breadcrumb */}
        {pageState !== 'input' && (
          <nav className="mb-6">
            <ol className="flex items-center gap-2 text-sm text-gray-500">
              <li>
                <button type="button" onClick={handleBackToInput} className="hover:text-primary-600 transition-colors">
                  New Idea
                </button>
              </li>
              {pageState === 'review' || pageState === 'generating' || pageState === 'explore' ? (
                <>
                  <li className="text-gray-300">/</li>
                  <li className={pageState === 'review' ? 'text-gray-900 font-medium' : ''}>Review Design</li>
                </>
              ) : null}
              {pageState === 'generating' || pageState === 'explore' ? (
                <>
                  <li className="text-gray-300">/</li>
                  <li className={pageState === 'generating' ? 'text-gray-900 font-medium' : ''}>Generate Code</li>
                </>
              ) : null}
              {pageState === 'explore' ? (
                <>
                  <li className="text-gray-300">/</li>
                  <li className="text-gray-900 font-medium">Explore Files</li>
                </>
              ) : null}
            </ol>
          </nav>
        )}

        {/* Page content */}
        {pageState === 'input' && (
          <div className="py-12">
            <div className="text-center mb-8">
              <h2 className="text-3xl font-bold text-gray-900 mb-3">
                Design & Generate Multi-Service Systems
              </h2>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                Describe your product idea and our AI-powered agent will architect a complete system design,
                then generate production-ready code for every service.
              </p>
            </div>
            <IdeaInput onSubmit={handleSubmitIdea} loading={loading} />
          </div>
        )}

        {pageState === 'review' && design && (
          <DesignReview
            design={design}
            approved={designApproved}
            onApprove={handleApprove}
            onRegen={handleRegen}
            onBack={handleBackToInput}
            loading={loading}
          />
        )}

        {pageState === 'generating' && projectId && (
          <div className="py-8">
            <ProgressStream
              projectId={projectId}
              onComplete={handleGenerationComplete}
            />
          </div>
        )}

        {pageState === 'explore' && projectId && (
          <ProjectExplorer projectId={projectId} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 mt-12">
        <div className="max-w-6xl mx-auto px-4 py-4 text-center text-sm text-gray-500">
          Multi-Service System Design Agent &mdash; Powered by{' '}
          <span className="font-medium">Anthropic Claude</span>
        </div>
      </footer>
    </div>
  );
}