
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { UploadCloud, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { api } from '@/api/api';
import { useData } from '@/context/DataContext';

export default function UploadPage() {
  const [trialSummary, setTrialSummary] = useState<File | null>(null);
  const [sitePerformance, setSitePerformance] = useState<File | null>(null);
  const [patientData, setPatientData] = useState<File | null>(null);
  
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const navigate = useNavigate();
  const { refreshData } = useData();

  const handleUpload = async () => {
    if (!trialSummary || !sitePerformance || !patientData) {
      setError("Please select all three required CSV files.");
      return;
    }

    setUploading(true);
    setError(null);
    try {
      await api.uploadDatasets(trialSummary, sitePerformance, patientData);
      await refreshData();
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || "Failed to upload datasets.");
      setUploading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto mt-10">
      <Card className="shadow-lg border-slate-200">
        <CardHeader className="bg-slate-50 border-b pb-6">
          <div className="flex items-center space-x-3">
            <div className="p-3 bg-blue-100 text-blue-700 rounded-full">
              <UploadCloud size={24} />
            </div>
            <div>
              <CardTitle className="text-2xl font-bold text-slate-800">Upload Clinical Data</CardTitle>
              <CardDescription className="text-slate-500 mt-1">
                Upload the latest extracts to automatically run the full analytics and AI diagnosis pipeline.
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="p-8 space-y-6">
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Upload Failed</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-4">
            <div className="grid grid-cols-3 gap-4 items-center">
              <span className="font-medium text-slate-700 col-span-1">Trial Summary (CSV)</span>
              <input 
                type="file" 
                accept=".csv"
                onChange={(e) => setTrialSummary(e.target.files?.[0] || null)}
                className="col-span-2 text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>
            <div className="grid grid-cols-3 gap-4 items-center">
              <span className="font-medium text-slate-700 col-span-1">Site Performance (CSV)</span>
              <input 
                type="file" 
                accept=".csv"
                onChange={(e) => setSitePerformance(e.target.files?.[0] || null)}
                className="col-span-2 text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>
            <div className="grid grid-cols-3 gap-4 items-center">
              <span className="font-medium text-slate-700 col-span-1">Patient Data (CSV)</span>
              <input 
                type="file" 
                accept=".csv"
                onChange={(e) => setPatientData(e.target.files?.[0] || null)}
                className="col-span-2 text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>
          </div>
          
          <div className="pt-6 border-t flex justify-end">
            <Button 
              onClick={handleUpload} 
              disabled={uploading || !trialSummary || !sitePerformance || !patientData}
              className="bg-blue-600 hover:bg-blue-700"
            >
              {uploading ? 'Processing Pipeline...' : 'Run Diagnostics'}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
