import { useState, useEffect } from 'react';
import type { SystemDesign } from '../types';

interface DesignReviewProps {
  design: SystemDesign;
  approved: boolean;
  onApprove: () => void;
  onRegen: (edited: SystemDesign) => void;
  onBack: () => void;
  loading?: boolean;
}

interface SectionProps {
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}

function CollapsibleSection({ title, children, defaultOpen = true }: SectionProps) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-4 py-3 bg-gray-50 hover:bg-gray-100 text-left font-semibold text-gray-800 transition-colors"
      >
        {title}
        <svg
          className={`w-5 h-5 transform transition-transform ${open ? 'rotate-180' : ''}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      {open && <div className="px-4 py-3 bg-white">{children}</div>}
    </div>
  );
}

function EditableField({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) {
  return (
    <div className="mb-3">
      <label className="block text-sm font-medium text-gray-600 mb-1">{label}</label>
      <textarea
        className="w-full px-3 py-2 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        rows={3}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}

export default function DesignReview({
  design,
  approved,
  onApprove,
  onRegen,
  onBack,
  loading = false,
}: DesignReviewProps) {
  const [editedDesign, setEditedDesign] = useState<SystemDesign>(() => JSON.parse(JSON.stringify(design)));

  useEffect(() => {
    setEditedDesign(JSON.parse(JSON.stringify(design)));
  }, [design]);

  const handleFieldChange = (field: keyof SystemDesign, value: string) => {
    setEditedDesign((prev) => ({ ...prev, [field]: value }));
  };

  const handleServiceChange = (index: number, field: string, value: string) => {
    setEditedDesign((prev) => {
      const services = [...prev.services];
      services[index] = { ...services[index], [field]: value };
      return { ...prev, services };
    });
  };

  const handleSubmitEdit = () => {
    onRegen(editedDesign);
  };

  return (
    <div className="w-full max-w-4xl mx-auto space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">{design.title}</h2>
          <p className="text-sm text-gray-500">
            {design.services.length} service{design.services.length !== 1 ? 's' : ''} defined
          </p>
        </div>
        <span
          className={`px-3 py-1 rounded-full text-sm font-medium ${
            approved ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
          }`}
        >
          {approved ? 'Approved' : 'Pending Review'}
        </span>
      </div>

      {/* Overview */}
      <CollapsibleSection title="Overview">
        <EditableField label="Overview" value={editedDesign.overview} onChange={(v) => handleFieldChange('overview', v)} />
      </CollapsibleSection>

      {/* Architecture */}
      <CollapsibleSection title="Architecture">
        <div className="mb-3">
          <label className="block text-sm font-medium text-gray-600 mb-1">Pattern</label>
          <input
            className="w-full px-3 py-2 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500"
            value={editedDesign.architecture.pattern}
            onChange={(e) =>
              setEditedDesign((prev) => ({
                ...prev,
                architecture: { ...prev.architecture, pattern: e.target.value },
              }))
            }
          />
        </div>
        <EditableField
          label="Description"
          value={editedDesign.architecture.description}
          onChange={(v) =>
            setEditedDesign((prev) => ({
              ...prev,
              architecture: { ...prev.architecture, description: v },
            }))
          }
        />
      </CollapsibleSection>

      {/* Services */}
      <CollapsibleSection title={`Services (${design.services.length})`}>
        {editedDesign.services.map((svc, idx) => (
          <div key={svc.name} className="mb-4 p-3 bg-gray-50 rounded-lg border border-gray-200">
            <h4 className="font-semibold text-gray-800 mb-2">{svc.name}</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-gray-500">Language</label>
                <input
                  className="w-full px-2 py-1 border border-gray-300 rounded text-sm"
                  value={svc.language}
                  onChange={(e) => handleServiceChange(idx, 'language', e.target.value)}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500">Framework</label>
                <input
                  className="w-full px-2 py-1 border border-gray-300 rounded text-sm"
                  value={svc.framework}
                  onChange={(e) => handleServiceChange(idx, 'framework', e.target.value)}
                />
              </div>
            </div>
            <div className="mt-2">
              <label className="block text-xs font-medium text-gray-500">Description</label>
              <textarea
                className="w-full px-2 py-1 border border-gray-300 rounded text-sm mt-1"
                rows={2}
                value={svc.description}
                onChange={(e) => handleServiceChange(idx, 'description', e.target.value)}
              />
            </div>
            <div className="mt-2 flex flex-wrap gap-1">
              {svc.dependencies.map((dep) => (
                <span key={dep} className="px-2 py-0.5 bg-primary-100 text-primary-800 text-xs rounded-full">
                  {dep}
                </span>
              ))}
            </div>
          </div>
        ))}
      </CollapsibleSection>

      {/* Data Flow */}
      <CollapsibleSection title="Data Flow">
        <EditableField label="Data Flow" value={editedDesign.data_flow} onChange={(v) => handleFieldChange('data_flow', v)} />
      </CollapsibleSection>

      {/* Deployment */}
      <CollapsibleSection title="Deployment">
        <div className="space-y-2">
          <div>
            <label className="block text-xs font-medium text-gray-500">Containerization</label>
            <input
              className="w-full px-2 py-1 border border-gray-300 rounded text-sm"
              value={editedDesign.deployment.containerization}
              onChange={(e) =>
                setEditedDesign((prev) => ({
                  ...prev,
                  deployment: { ...prev.deployment, containerization: e.target.value },
                }))
              }
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500">Orchestration</label>
            <input
              className="w-full px-2 py-1 border border-gray-300 rounded text-sm"
              value={editedDesign.deployment.orchestration}
              onChange={(e) =>
                setEditedDesign((prev) => ({
                  ...prev,
                  deployment: { ...prev.deployment, orchestration: e.target.value },
                }))
              }
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500">CI/CD</label>
            <input
              className="w-full px-2 py-1 border border-gray-300 rounded text-sm"
              value={editedDesign.deployment.ci_cd}
              onChange={(e) =>
                setEditedDesign((prev) => ({
                  ...prev,
                  deployment: { ...prev.deployment, ci_cd: e.target.value },
                }))
              }
            />
          </div>
        </div>
      </CollapsibleSection>

      {/* Security */}
      <CollapsibleSection title="Security">
        <ul className="list-disc pl-5 space-y-1">
          {editedDesign.security.map((item, idx) => (
            <li key={idx} className="text-sm text-gray-700">
              <input
                className="w-full px-2 py-1 border border-gray-300 rounded text-sm"
                value={item}
                onChange={(e) => {
                  const value = e.target.value;
                  setEditedDesign((prev) => {
                    const newSecurity = [...prev.security];
                    newSecurity[idx] = value;
                    return { ...prev, security: newSecurity };
                  });
                }}
              />
            </li>
          ))}
        </ul>
      </CollapsibleSection>

      {/* Scalability */}
      <CollapsibleSection title="Scalability">
        <EditableField label="Scalability" value={editedDesign.scalability} onChange={(v) => handleFieldChange('scalability', v)} />
      </CollapsibleSection>

      {/* Actions */}
      <div className="flex items-center justify-between pt-4 border-t border-gray-200">
        <button
          type="button"
          onClick={onBack}
          className="px-4 py-2 text-gray-600 hover:text-gray-800 font-medium transition-colors"
        >
          ← Back
        </button>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={handleSubmitEdit}
            disabled={loading}
            className="px-5 py-2 bg-gray-600 text-white font-medium rounded-lg hover:bg-gray-700 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Regenerating...' : 'Edit & Regenerate'}
          </button>
          <button
            type="button"
            onClick={onApprove}
            disabled={loading}
            className="px-6 py-2 bg-green-600 text-white font-medium rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Processing...' : 'Approve Design'}
          </button>
        </div>
      </div>
    </div>
  );
}