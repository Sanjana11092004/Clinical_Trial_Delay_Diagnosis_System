
import { Navigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Clock, TrendingUp } from 'lucide-react';
import { useData } from '@/context/DataContext';
import { LoadingState, ErrorState } from '@/components/shared/StateDisplay';

export default function RecommendationsPage() {
  const { data, loading, error } = useData();

  if (loading) return <LoadingState />;
  if (error) return <ErrorState error={error} />;
  if (!data) return <Navigate to="/upload" replace />;

  const { recommendations } = data;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-800">Corrective Actions</h2>
        <p className="text-slate-500">Prioritized interventions to mitigate trial delays.</p>
      </div>

      <div className="grid gap-6">
        {recommendations?.map((rec: any, idx: number) => (
          <Card key={idx} className="border-t-4 shadow-sm" style={{ 
            borderTopColor: rec.Priority === 'High' ? '#ef4444' : rec.Priority === 'Medium' ? '#f97316' : '#22c55e'
          }}>
            <CardHeader className="pb-2 bg-slate-50/50">
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                    Addresses: {rec.Mapped_Root_Cause || rec["Mapped Root Cause"]}
                  </div>
                  <CardTitle className="text-lg text-slate-800 leading-tight">
                    {rec.Action}
                  </CardTitle>
                </div>
                <div className={`px-3 py-1 rounded text-xs font-bold ${
                  rec.Priority === 'High' ? 'bg-red-100 text-red-700' :
                  rec.Priority === 'Medium' ? 'bg-orange-100 text-orange-700' :
                  'bg-green-100 text-green-700'
                }`}>
                  {rec.Priority}
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-4">
              <div className="grid md:grid-cols-2 gap-6">
                <div className="space-y-3">
                  <div className="flex items-start">
                    <Clock className="w-4 h-4 mr-2 text-slate-400 mt-0.5 flex-shrink-0" />
                    <div>
                      <span className="text-xs font-semibold text-slate-700 block">Timeline</span>
                      <span className="text-sm text-slate-600">{rec.Timeline}</span>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <TrendingUp className="w-4 h-4 mr-2 text-slate-400 mt-0.5 flex-shrink-0" />
                    <div>
                      <span className="text-xs font-semibold text-slate-700 block">Expected Impact</span>
                      <span className="text-sm text-slate-600">{rec.Expected_Business_Impact || rec["Expected Business Impact"]}</span>
                    </div>
                  </div>
                </div>
                
                <div className="bg-slate-50 p-4 rounded-md border border-slate-100">
                  <span className="text-xs font-semibold text-slate-700 block mb-1">Rationale</span>
                  <p className="text-sm text-slate-600 leading-relaxed">
                    {rec.Rationale}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
        
        {(!recommendations || recommendations.length === 0) && (
          <div className="p-8 text-center text-slate-500 border rounded-lg bg-white shadow-sm">
            No actionable recommendations available.
          </div>
        )}
      </div>
    </div>
  );
}
