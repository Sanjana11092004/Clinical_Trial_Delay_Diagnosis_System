
import { Navigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useData } from '@/context/DataContext';
import { LoadingState, ErrorState } from '@/components/shared/StateDisplay';

export default function DashboardOverview() {
  const { data, loading, error } = useData();

  if (loading) return <LoadingState />;
  if (error) return <ErrorState error={error} />;
  
  // If no data exists, redirect to upload
  if (!data) return <Navigate to="/upload" replace />;

  const { kpis, root_causes } = data;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-800">Overview</h2>
        <p className="text-slate-500">Summary of trial performance and key metrics.</p>
      </div>
      
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Planned Enrollment</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{kpis?.total_planned_enrollment?.toLocaleString() || 0}</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Current Enrollment</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{kpis?.current_enrollment?.toLocaleString() || 0}</div>
            <p className="text-xs text-slate-500">
              {((kpis?.enrollment_completion_pct || 0) * 100).toFixed(1)}% completed
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Sites</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{kpis?.active_sites || 0}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Activation Delay</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-600">{(kpis?.average_activation_delay || 0).toFixed(1)} days</div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        <Card className="col-span-4">
          <CardHeader>
            <CardTitle>Identified Root Causes</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {root_causes?.length > 0 ? (
                root_causes.map((rc: any, idx: number) => (
                  <div key={idx} className="flex items-center justify-between p-4 border rounded-lg bg-white">
                    <div>
                      <h4 className="font-semibold text-slate-800">{rc.Root_Cause || rc["Root Cause"]}</h4>
                      <p className="text-sm text-slate-500">{rc.Category}</p>
                    </div>
                    <div className={`px-3 py-1 rounded-full text-xs font-semibold ${
                      rc.Severity === 'High' ? 'bg-red-100 text-red-700' :
                      rc.Severity === 'Medium' ? 'bg-orange-100 text-orange-700' :
                      'bg-green-100 text-green-700'
                    }`}>
                      {rc.Severity} Priority
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-500">No major root causes identified.</p>
              )}
            </div>
          </CardContent>
        </Card>
        
        <Card className="col-span-3">
          <CardHeader>
            <CardTitle>AI Executive Summary</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-600 leading-relaxed">
              {data?.ai_insights?.["Executive Summary"] || "AI summary not available."}
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
