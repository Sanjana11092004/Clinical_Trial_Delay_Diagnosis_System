
import { Navigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useData } from '@/context/DataContext';
import { LoadingState, ErrorState } from '@/components/shared/StateDisplay';

export default function RCAPage() {
  const { data, loading, error } = useData();

  if (loading) return <LoadingState />;
  if (error) return <ErrorState error={error} />;
  if (!data) return <Navigate to="/upload" replace />;

  const { root_causes } = data;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-800">Root Cause Analysis</h2>
        <p className="text-slate-500">Rule-based detection of underlying operational bottlenecks.</p>
      </div>

      <div className="grid gap-6">
        {root_causes?.map((rc: any, idx: number) => (
          <Card key={idx} className="border-l-4" style={{ 
            borderLeftColor: rc.Severity === 'High' ? '#ef4444' : rc.Severity === 'Medium' ? '#f97316' : '#22c55e'
          }}>
            <CardHeader className="pb-3">
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-sm font-medium text-slate-500 mb-1">{rc.Category}</div>
                  <CardTitle className="text-xl text-slate-800">{rc.Root_Cause || rc["Root Cause"]}</CardTitle>
                </div>
                <div className="flex flex-col items-end">
                  <span className={`px-3 py-1 rounded-full text-xs font-bold ${
                    rc.Severity === 'High' ? 'bg-red-100 text-red-700' :
                    rc.Severity === 'Medium' ? 'bg-orange-100 text-orange-700' :
                    'bg-green-100 text-green-700'
                  }`}>
                    {rc.Severity} Priority
                  </span>
                  <span className="text-xs text-slate-400 mt-2">
                    Confidence: {(rc.Confidence_Score || rc["Confidence Score"] || 0) * 100}%
                  </span>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="p-4 bg-slate-50 rounded-md border text-sm text-slate-700">
                  <span className="font-semibold block mb-1">Supporting Evidence:</span>
                  {rc.Supporting_Evidence || rc["Supporting Evidence"]}
                </div>
                
                <div>
                  <span className="font-semibold text-sm text-slate-800">Affected Sites: </span>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {(rc.Affected_Sites_Countries?.sites || rc["Affected Sites/Countries"]?.sites || []).map((site: string) => (
                      <span key={site} className="px-2 py-1 bg-white border rounded text-xs text-slate-600 shadow-sm">
                        {site}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
        
        {(!root_causes || root_causes.length === 0) && (
          <div className="p-8 text-center text-slate-500 border rounded-lg bg-white shadow-sm">
            No root causes were identified from the current datasets.
          </div>
        )}
      </div>
    </div>
  );
}
