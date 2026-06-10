import { useState, useEffect, useCallback } from 'react';
import type { GeneratedFile } from '../types';
import { listProjectFiles } from '../api/client';

interface ProjectExplorerProps {
  projectId: number;
}

interface TreeNode {
  name: string;
  type: 'folder' | 'file';
  children?: TreeNode[];
  file?: GeneratedFile;
}

function buildFileTree(files: GeneratedFile[]): TreeNode[] {
  const root: TreeNode[] = [];

  for (const file of files) {
    const parts = file.file_path.split('/');
    let currentLevel = root;

    for (let i = 0; i < parts.length; i++) {
      const part = parts[i];
      const isLast = i === parts.length - 1;

      if (isLast) {
        currentLevel.push({
          name: part,
          type: 'file',
          file,
        });
      } else {
        let existing = currentLevel.find((n) => n.name === part && n.type === 'folder');
        if (!existing) {
          existing = { name: part, type: 'folder', children: [] };
          currentLevel.push(existing);
        }
        existing.children ??= [];
        currentLevel = existing.children;
      }
    }
  }

  return root;
}

const LANG_MAP: Record<string, string> = {
  py: 'python',
  js: 'javascript',
  ts: 'typescript',
  tsx: 'typescript',
  jsx: 'javascript',
  html: 'html',
  css: 'css',
  json: 'json',
  yml: 'yaml',
  yaml: 'yaml',
  md: 'markdown',
  txt: 'text',
  dockerfile: 'dockerfile',
  sh: 'bash',
};

function getLanguage(filePath: string): string {
  const parts = filePath.toLowerCase().split('.');
  const ext = parts[parts.length - 1];
  if (filePath.toLowerCase().endsWith('dockerfile')) return 'dockerfile';
  return LANG_MAP[ext] || 'text';
}

function FileTreeNode({
  node,
  depth,
  selectedFile,
  onSelect,
}: {
  node: TreeNode;
  depth: number;
  selectedFile: string | null;
  onSelect: (f: GeneratedFile) => void;
}) {
  const [expanded, setExpanded] = useState(depth < 2);

  if (node.type === 'folder') {
    return (
      <div>
        <button
          type="button"
          onClick={() => setExpanded(!expanded)}
          className="flex items-center gap-1 w-full text-left px-2 py-1 hover:bg-gray-100 rounded text-sm font-medium text-gray-700 transition-colors"
          style={{ paddingLeft: `${depth * 16 + 8}px` }}
        >
          <svg className={`w-4 h-4 transition-transform ${expanded ? 'rotate-90' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
          <svg className="w-4 h-4 text-yellow-500" fill="currentColor" viewBox="0 0 20 20">
            <path d="M2 6a2 2 0 012-2h5l2 2h5a2 2 0 012 2v6a2 2 0 01-2 2H4a2 2 0 01-2-2V6z" />
          </svg>
          {node.name}
        </button>
        {expanded &&
          node.children?.map((child) => (
            <FileTreeNode
              key={child.name}
              node={child}
              depth={depth + 1}
              selectedFile={selectedFile}
              onSelect={onSelect}
            />
          ))}
      </div>
    );
  }

  const isSelected = selectedFile === node.file?.file_path;
  return (
    <button
      type="button"
      onClick={() => node.file && onSelect(node.file)}
      className={`flex items-center gap-1 w-full text-left px-2 py-1 rounded text-sm transition-colors ${
        isSelected ? 'bg-primary-100 text-primary-800 font-medium' : 'hover:bg-gray-100 text-gray-600'
      }`}
      style={{ paddingLeft: `${depth * 16 + 8}px` }}
    >
      <svg className="w-4 h-4 text-gray-400 shrink-0" fill="currentColor" viewBox="0 0 20 20">
        <path
          fillRule="evenodd"
          d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z"
        />
        <path
          fillRule="evenodd"
          d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z"
          clipRule="evenodd"
        />
      </svg>
      {node.name}
    </button>
  );
}

export default function ProjectExplorer({ projectId }: ProjectExplorerProps) {
  const [files, setFiles] = useState<GeneratedFile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<GeneratedFile | null>(null);
  const [tree, setTree] = useState<TreeNode[]>([]);

  const loadFiles = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await listProjectFiles(projectId);
      setFiles(response.files);
      setTree(buildFileTree(response.files));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load files');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadFiles();
  }, [loadFiles]);

  const handleSelectFile = (file: GeneratedFile) => {
    setSelectedFile(file);
  };

  const handleDownloadAll = async () => {
    let url: string | null = null;
    try {
      let content = '';
      for (const file of files) {
        content += `\n${'='.repeat(60)}\n`;
        content += `FILE: ${file.file_path}\n`;
        content += `${'='.repeat(60)}\n`;
        content += file.content;
        content += '\n';
      }

      const blob = new Blob([content], { type: 'text/plain' });
      url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `project-${projectId}-files.txt`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to download files');
    } finally {
      if (url) {
        URL.revokeObjectURL(url);
      }
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <svg className="animate-spin h-6 w-6 text-primary-500" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-red-50 text-red-700 rounded-lg">
        <p className="font-medium">Failed to load files</p>
        <p className="text-sm mt-1">{error}</p>
        <button
          type="button"
          onClick={loadFiles}
          className="mt-2 px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  if (files.length === 0) {
    return (
      <div className="p-8 text-center text-gray-500">
        <p className="text-lg font-medium">No files generated yet</p>
        <p className="text-sm mt-1">Approve the design and generate code to see files here.</p>
      </div>
    );
  }

  const groupedByService = files.reduce<Record<string, GeneratedFile[]>>((acc, f) => {
    if (!acc[f.service_name]) acc[f.service_name] = [];
    acc[f.service_name].push(f);
    return acc;
  }, {});

  return (
    <div className="w-full max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-800">Generated Files ({files.length})</h3>
        <button
          type="button"
          onClick={handleDownloadAll}
          className="flex items-center gap-1 px-3 py-1.5 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
          Download All
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* File tree */}
        <div className="md:col-span-1 bg-white border border-gray-200 rounded-lg overflow-hidden">
          <div className="px-3 py-2 bg-gray-50 border-b border-gray-200 text-sm font-semibold text-gray-700">
            Project Files
          </div>
          <div className="p-2 max-h-[70vh] overflow-y-auto">
            {tree.map((node) => (
              <FileTreeNode
                key={node.name}
                node={node}
                depth={0}
                selectedFile={selectedFile?.file_path ?? null}
                onSelect={handleSelectFile}
              />
            ))}
          </div>
        </div>

        {/* File viewer */}
        <div className="md:col-span-2 bg-white border border-gray-200 rounded-lg overflow-hidden">
          {selectedFile ? (
            <>
              <div className="px-4 py-2 bg-gray-50 border-b border-gray-200 flex items-center justify-between">
                <div>
                  <span className="text-sm font-semibold text-gray-800">{selectedFile.file_path}</span>
                  <span className="ml-2 px-2 py-0.5 bg-gray-200 text-gray-600 text-xs rounded-full">
                    {selectedFile.service_name}
                  </span>
                </div>
                <span className="text-xs text-gray-500 uppercase">{getLanguage(selectedFile.file_path)}</span>
              </div>
              <pre className="p-4 overflow-x-auto max-h-[70vh] overflow-y-auto text-sm">
                <code>{selectedFile.content}</code>
              </pre>
            </>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-400">
              <p>Select a file from the tree to view its contents</p>
            </div>
          )}
        </div>
      </div>

      {/* Service summary */}
      <div className="mt-4 flex flex-wrap gap-2">
        {Object.entries(groupedByService).map(([svcName, svcFiles]) => (
          <div key={svcName} className="px-3 py-1.5 bg-gray-100 rounded-lg text-sm text-gray-700">
            <span className="font-medium">{svcName}</span>
            <span className="ml-1 text-gray-500">({svcFiles.length} files)</span>
          </div>
        ))}
      </div>
    </div>
  );
}