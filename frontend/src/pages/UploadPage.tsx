import { useState, useRef, useCallback, DragEvent, ChangeEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  UploadCloud, AlertCircle, CheckCircle2, XCircle,
  AlertTriangle, FileText, X, ChevronRight,
  Loader2, Lock, Zap, FileSpreadsheet, FilePlus,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { api } from '@/api/api';
import { useData } from '@/context/DataContext';

// ── Types ────────────────────────────────────────────────────────────────────

interface ClassificationResult {
  original_filename: string;
  dataset_type: string | null;
  display_name: string;
  classification_confidence: number;
  matched_columns: string[];
  missing_required_columns: string[];
  validation_status: 'classified' | 'unclassified' | 'error' | 'warning';
  validation_warnings: string[];
  records: number;
}

interface CapabilityReport {
  available_analyses: string[];
  unavailable_analyses: string[];
  missing_datasets: string[];
  full_pipeline_available: boolean;
}

interface GenericUploadResult {
  pipeline_status: 'success' | 'partial' | 'failed';
  message: string;
  classification_results: ClassificationResult[];
  capability: CapabilityReport;
}

// ── Small helpers ─────────────────────────────────────────────────────────────

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function fileIcon(filename: string) {
  const ext = filename.split('.').pop()?.toLowerCase();
  if (ext === 'xlsx' || ext === 'xls') return <FileSpreadsheet className="h-4 w-4 text-emerald-600" />;
  return <FileText className="h-4 w-4 text-blue-500" />;
}

function StatusIcon({ status }: { status: ClassificationResult['validation_status'] }) {
  switch (status) {
    case 'classified':   return <CheckCircle2 className="h-5 w-5 text-emerald-600 flex-shrink-0" />;
    case 'warning':      return <AlertTriangle className="h-5 w-5 text-amber-500 flex-shrink-0" />;
    case 'error':        return <XCircle       className="h-5 w-5 text-red-500 flex-shrink-0" />;
    case 'unclassified': return <AlertCircle   className="h-5 w-5 text-slate-400 flex-shrink-0" />;
  }
}

const DATASET_INFO: Record<string, { icon: string; description: string; unlocks: string[] }> = {
  'Patient Dataset': {
    icon: '👤',
    description: 'Individual patient records with screening and enrollment status.',
    unlocks: ['Enrollment Trend', 'Screening Failure', 'Patient Demographics'],
  },
  'Site Performance Dataset': {
    icon: '🏥',
    description: 'Site-level enrollment targets, activation delays, and screening rates.',
    unlocks: ['Site Performance', 'Activation Delay', 'Country Comparison', 'RCA Engine'],
  },
  'Trial Summary Dataset': {
    icon: '📋',
    description: 'Overall trial metrics, planned enrollment, and site counts.',
    unlocks: ['Overall Trial KPIs', 'Full Trial Diagnosis'],
  },
};

// ════════════════════════════════════════════════════════════════════════════════
// Upload Page — File Selection Stage
// ════════════════════════════════════════════════════════════════════════════════

export default function UploadPage() {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isDragging, setIsDragging]       = useState(false);
  const [uploading, setUploading]         = useState(false);
  const [globalError, setGlobalError]     = useState<string | null>(null);
  const [uploadResult, setUploadResult]   = useState<GenericUploadResult | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate     = useNavigate();
  const { refreshData } = useData();

  // ── File management ─────────────────────────────────────────────────────────

  const addFiles = useCallback((incoming: FileList | File[]) => {
    const arr = Array.from(incoming);
    setSelectedFiles(prev => {
      const existing = new Set(prev.map(f => f.name));
      return [...prev, ...arr.filter(f => !existing.has(f.name))];
    });
  }, []);

  const removeFile = (index: number) =>
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));

  const handleDragOver  = (e: DragEvent<HTMLDivElement>) => { e.preventDefault(); setIsDragging(true);  };
  const handleDragLeave = ()                              => setIsDragging(false);
  const handleDrop      = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files.length) addFiles(e.dataTransfer.files);
  };
  const handleInput = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.length) addFiles(e.target.files);
    e.target.value = '';  // allow re-selecting same file
  };

  // ── Upload handler ──────────────────────────────────────────────────────────

  const handleUpload = async () => {
    if (!selectedFiles.length) return;
    setUploading(true);
    setGlobalError(null);
    try {
      const result: GenericUploadResult = await api.uploadGeneric(selectedFiles);
      setUploadResult(result);
      if (result.pipeline_status !== 'failed') await refreshData();
    } catch (err: any) {
      setGlobalError(err.response?.data?.detail || err.message || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const reset = () => { setSelectedFiles([]); setUploadResult(null); setGlobalError(null); };

  // ── Results view ────────────────────────────────────────────────────────────

  if (uploadResult) {
    return (
      <ResultsView
        result={uploadResult}
        onReset={reset}
        onDashboard={() => navigate('/')}
      />
    );
  }

  // ── Selection view ──────────────────────────────────────────────────────────

  return (
    <div className="max-w-3xl mx-auto mt-10 space-y-5">

      {/* Page header */}
      <div className="flex items-center space-x-4">
        <div className="p-3 bg-blue-100 text-blue-700 rounded-xl">
          <UploadCloud size={26} />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Upload Clinical Data</h1>
          <p className="text-slate-500 text-sm mt-0.5">
            Drop any CSV or Excel files — the system will automatically identify, validate,
            and route each dataset.
          </p>
        </div>
      </div>

      {globalError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Upload Error</AlertTitle>
          <AlertDescription>{globalError}</AlertDescription>
        </Alert>
      )}

      {/* Drop zone */}
      <Card className="shadow-md border-slate-200 overflow-hidden">
        <CardContent className="p-0">
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`flex flex-col items-center justify-center py-14 px-8 cursor-pointer
              border-2 border-dashed rounded-xl transition-all duration-200
              ${isDragging
                ? 'border-blue-500 bg-blue-50'
                : 'border-slate-200 bg-slate-50 hover:bg-slate-100 hover:border-slate-300'
              }`}
          >
            <UploadCloud
              className={`h-14 w-14 mb-4 transition-colors ${isDragging ? 'text-blue-500' : 'text-slate-300'}`}
            />
            <p className="text-base font-semibold text-slate-700">
              {isDragging ? 'Release to add files' : 'Drag & drop files here'}
            </p>
            <p className="text-sm text-slate-400 mt-1">or click to browse your computer</p>
            <p className="text-xs text-slate-400 mt-3 px-4 text-center">
              Accepts <span className="font-medium text-slate-600">CSV, XLSX, XLS</span> — any filename — up to 10 MB each.
              Upload one file, several files, or all three dataset types at once.
            </p>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={handleInput}
          />
        </CardContent>
      </Card>

      {/* Selected files list */}
      {selectedFiles.length > 0 && (
        <Card className="shadow-sm border-slate-200">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold text-slate-700 uppercase tracking-wider">
              Selected Files ({selectedFiles.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {selectedFiles.map((file, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between px-4 py-3 bg-slate-50
                           rounded-lg border border-slate-200 hover:border-slate-300 transition-colors"
              >
                <div className="flex items-center space-x-3">
                  {fileIcon(file.name)}
                  <div>
                    <p className="text-sm font-medium text-slate-800 leading-none">{file.name}</p>
                    <p className="text-xs text-slate-400 mt-1">{formatSize(file.size)}</p>
                  </div>
                </div>
                <button
                  onClick={() => removeFile(idx)}
                  className="p-1 text-slate-400 hover:text-red-500 rounded-md transition-colors"
                  aria-label={`Remove ${file.name}`}
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ))}

            <div className="flex items-center justify-between pt-4 border-t mt-4">
              <button
                onClick={reset}
                className="text-sm text-slate-400 hover:text-slate-600 transition-colors"
              >
                Clear all
              </button>
              <Button
                id="upload-submit-btn"
                onClick={handleUpload}
                disabled={uploading}
                className="bg-blue-600 hover:bg-blue-700 shadow-md"
              >
                {uploading
                  ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" /> Analyzing datasets…</>
                  : <><Zap className="h-4 w-4 mr-2" /> Analyze &amp; Run Pipeline</>
                }
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Dataset reference guide */}
      <Card className="border-slate-200 bg-white/50 shadow-sm">
        <CardHeader className="pb-3">
          <CardTitle className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
            Recognised Dataset Types
          </CardTitle>
          <CardDescription className="text-xs text-slate-400">
            Files are classified automatically by their column names — filename doesn't matter.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {Object.entries(DATASET_INFO).map(([name, info]) => (
              <div
                key={name}
                className="p-4 bg-slate-50 rounded-xl border border-slate-200 hover:border-slate-300 transition-colors"
              >
                <div className="flex items-center space-x-2 mb-2">
                  <span className="text-lg">{info.icon}</span>
                  <p className="text-xs font-semibold text-slate-700">{name}</p>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{info.description}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Results View
// ════════════════════════════════════════════════════════════════════════════════

function ResultsView({
  result,
  onReset,
  onDashboard,
}: {
  result: GenericUploadResult;
  onReset: () => void;
  onDashboard: () => void;
}) {
  const { pipeline_status, message, classification_results, capability } = result;

  const bannerStyles = {
    success: { bg: 'bg-emerald-50 border-emerald-200', text: 'text-emerald-800', icon: <CheckCircle2 className="h-5 w-5 text-emerald-600" /> },
    partial:  { bg: 'bg-amber-50 border-amber-200',    text: 'text-amber-800',   icon: <AlertTriangle className="h-5 w-5 text-amber-500" /> },
    failed:   { bg: 'bg-red-50 border-red-200',         text: 'text-red-800',    icon: <XCircle       className="h-5 w-5 text-red-500" /> },
  }[pipeline_status];

  const bannerTitle = {
    success: 'Full Pipeline Complete',
    partial:  'Partial Pipeline Complete',
    failed:   'Pipeline Could Not Run',
  }[pipeline_status];

  return (
    <div className="max-w-4xl mx-auto mt-6 space-y-6">

      {/* Status banner */}
      <div className={`flex items-start space-x-3 p-4 rounded-xl border ${bannerStyles.bg}`}>
        <div className="mt-0.5">{bannerStyles.icon}</div>
        <div>
          <p className={`font-semibold ${bannerStyles.text}`}>{bannerTitle}</p>
          <p className={`text-sm mt-0.5 ${bannerStyles.text} opacity-80`}>{message}</p>
        </div>
      </div>

      {/* Per-file classification cards */}
      <Card className="shadow-sm border-slate-200">
        <CardHeader className="pb-3 border-b border-slate-100">
          <CardTitle className="text-sm font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
            <FilePlus className="h-4 w-4 text-slate-400" />
            Classification Results
            <span className="ml-1 px-2 py-0.5 bg-slate-100 rounded-full text-xs font-medium text-slate-500">
              {classification_results.length} file{classification_results.length !== 1 ? 's' : ''}
            </span>
          </CardTitle>
        </CardHeader>
        <CardContent className="divide-y divide-slate-100 p-0">
          {classification_results.map((r, idx) => (
            <ClassificationCard key={idx} result={r} />
          ))}
        </CardContent>
      </Card>

      {/* Analytics capability summary */}
      <CapabilitySummary capability={capability} />

      {/* Action buttons */}
      <div className="flex items-center justify-between">
        <Button variant="outline" onClick={onReset} className="border-slate-300">
          <UploadCloud className="h-4 w-4 mr-2" />
          Upload More Files
        </Button>
        {pipeline_status !== 'failed' && (
          <Button
            id="go-to-dashboard-btn"
            onClick={onDashboard}
            className="bg-blue-600 hover:bg-blue-700 shadow-md"
          >
            Go to Dashboard
            <ChevronRight className="ml-1 h-4 w-4" />
          </Button>
        )}
      </div>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Classification Card (per file)
// ════════════════════════════════════════════════════════════════════════════════

function ClassificationCard({ result }: { result: ClassificationResult }) {
  const borderAccent: Record<ClassificationResult['validation_status'], string> = {
    classified:   'border-l-emerald-500',
    warning:      'border-l-amber-400',
    error:        'border-l-red-500',
    unclassified: 'border-l-slate-300',
  };

  const confidencePct = Math.round(result.classification_confidence * 100);

  return (
    <div className={`px-6 py-4 border-l-4 ${borderAccent[result.validation_status]}`}>
      {/* Header row */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-2 min-w-0">
          <StatusIcon status={result.validation_status} />
          <div className="min-w-0">
            <p className="text-sm font-semibold text-slate-800 truncate">{result.original_filename}</p>
            <p className="text-xs text-slate-400 mt-0.5">
              {result.records.toLocaleString()} records
              {result.display_name !== 'Unknown Dataset' && (
                <> · <span className="font-medium text-slate-600">{result.display_name}</span></>
              )}
            </p>
          </div>
        </div>

        {/* Confidence badge */}
        {result.classification_confidence > 0 && (
          <div className="flex items-center gap-2 flex-shrink-0">
            <div className="text-right">
              <p className="text-xs text-slate-400">Confidence</p>
              <p className="text-sm font-bold text-slate-700">{confidencePct}%</p>
            </div>
            <div className="w-12 h-12 relative">
              <svg viewBox="0 0 36 36" className="w-12 h-12 -rotate-90">
                <circle cx="18" cy="18" r="14" fill="none" stroke="#e2e8f0" strokeWidth="4" />
                <circle
                  cx="18" cy="18" r="14" fill="none"
                  stroke={confidencePct >= 90 ? '#10b981' : confidencePct >= 75 ? '#3b82f6' : '#f59e0b'}
                  strokeWidth="4"
                  strokeDasharray={`${confidencePct * 0.88} 88`}
                  strokeLinecap="round"
                />
              </svg>
            </div>
          </div>
        )}
      </div>

      {/* Matched columns */}
      {result.matched_columns.length > 0 && (
        <div className="mt-3 ml-7">
          <p className="text-xs font-medium text-slate-500 mb-1.5">
            Matched columns ({result.matched_columns.length})
          </p>
          <div className="flex flex-wrap gap-1">
            {result.matched_columns.slice(0, 12).map(col => (
              <span
                key={col}
                className="text-xs px-2 py-0.5 bg-emerald-50 text-emerald-700
                           border border-emerald-200 rounded-full font-medium"
              >
                {col}
              </span>
            ))}
            {result.matched_columns.length > 12 && (
              <span className="text-xs text-slate-400 self-center">
                +{result.matched_columns.length - 12} more
              </span>
            )}
          </div>
        </div>
      )}

      {/* Missing required columns */}
      {result.missing_required_columns.length > 0 && (
        <div className="mt-3 ml-7">
          <p className="text-xs font-medium text-red-600 mb-1.5">
            Missing required columns ({result.missing_required_columns.length})
          </p>
          <div className="flex flex-wrap gap-1">
            {result.missing_required_columns.map(col => (
              <span
                key={col}
                className="text-xs px-2 py-0.5 bg-red-50 text-red-700
                           border border-red-200 rounded-full font-medium"
              >
                {col}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Warnings */}
      {result.validation_warnings.length > 0 && (
        <div className="mt-3 ml-7 space-y-1.5">
          {result.validation_warnings.map((w, i) => (
            <div
              key={i}
              className="flex items-start gap-2 text-xs bg-amber-50 text-amber-800
                         border border-amber-200 rounded-lg px-3 py-2"
            >
              <AlertTriangle className="h-3.5 w-3.5 flex-shrink-0 mt-0.5" />
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Capability Summary Panel
// ════════════════════════════════════════════════════════════════════════════════

function CapabilitySummary({ capability }: { capability: CapabilityReport }) {
  const { available_analyses, unavailable_analyses, missing_datasets, full_pipeline_available } = capability;

  return (
    <Card className="shadow-sm border-slate-200">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-semibold text-slate-700 uppercase tracking-wider">
            Analytics Capability
          </CardTitle>
          <span className={`text-xs font-semibold px-3 py-1 rounded-full border ${
            full_pipeline_available
              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
              : 'bg-amber-50 text-amber-700 border-amber-200'
          }`}>
            {full_pipeline_available ? '✓ Full Diagnosis Ready' : '⚠ Partial Analysis Only'}
          </span>
        </div>
      </CardHeader>

      <CardContent className="pt-5 space-y-6">

        {/* Available analyses */}
        {available_analyses.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
              Available ({available_analyses.length})
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {available_analyses.map(a => (
                <div key={a} className="flex items-center gap-2 text-sm text-emerald-700 bg-emerald-50
                                        border border-emerald-100 rounded-lg px-3 py-2">
                  <CheckCircle2 className="h-4 w-4 flex-shrink-0" />
                  {a}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Unavailable analyses */}
        {unavailable_analyses.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
              Unavailable ({unavailable_analyses.length})
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {unavailable_analyses.map(a => (
                <div key={a} className="flex items-center gap-2 text-sm text-slate-400 bg-slate-50
                                        border border-slate-100 rounded-lg px-3 py-2">
                  <XCircle className="h-4 w-4 flex-shrink-0 text-slate-300" />
                  {a}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Missing dataset cards — informative "Dataset Not Available" blocks */}
        {missing_datasets.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
              Missing Datasets — Upload to Unlock More Analyses
            </p>
            <div className="space-y-3">
              {missing_datasets.map(ds => {
                const info = DATASET_INFO[ds];
                return (
                  <div
                    key={ds}
                    className="flex items-start gap-4 p-4 rounded-xl border border-dashed
                               border-slate-300 bg-slate-50 hover:bg-slate-100 transition-colors"
                  >
                    <div className="p-2 bg-slate-200 rounded-lg flex-shrink-0">
                      <Lock className="h-4 w-4 text-slate-500" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-base">{info?.icon ?? '📁'}</span>
                        <p className="text-sm font-semibold text-slate-700">
                          {ds}
                          <span className="ml-2 text-xs font-normal text-slate-400 bg-slate-200
                                           px-2 py-0.5 rounded-full">
                            Not Uploaded
                          </span>
                        </p>
                      </div>
                      {info && (
                        <>
                          <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
                            {info.description}
                          </p>
                          <p className="text-xs text-slate-500 mt-1.5">
                            <span className="font-medium">Unlocks: </span>
                            {info.unlocks.join(', ')}.
                          </p>
                        </>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
