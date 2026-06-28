import { Link, useLocation } from 'react-router-dom';
import { LayoutDashboard, Activity, Target, BrainCircuit, ListChecks, UploadCloud } from 'lucide-react';
import { cn } from '@/lib/utils';

const navItems = [
  { name: 'Dashboard Overview', path: '/', icon: LayoutDashboard },
  { name: 'Analytics', path: '/analytics', icon: Activity },
  { name: 'Root Cause Analysis', path: '/rca', icon: Target },
  { name: 'AI Insights', path: '/insights', icon: BrainCircuit },
  { name: 'Recommendations', path: '/recommendations', icon: ListChecks },
  { name: 'Dataset Upload', path: '/upload', icon: UploadCloud },
];

export function Sidebar() {
  const location = useLocation();

  return (
    <div className="flex h-screen w-64 flex-col bg-slate-900 text-slate-100">
      <div className="flex h-16 items-center px-6 font-bold text-lg border-b border-slate-800 tracking-tight">
        <span className="text-blue-400 mr-2">CT</span> Diagnostix
      </div>
      <nav className="flex-1 space-y-1 px-3 py-4">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <Link
              key={item.name}
              to={item.path}
              className={cn(
                'flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors',
                isActive 
                  ? 'bg-blue-600 text-white shadow-sm' 
                  : 'text-slate-300 hover:bg-slate-800 hover:text-white'
              )}
            >
              <item.icon className="mr-3 h-5 w-5 flex-shrink-0" />
              {item.name}
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t border-slate-800">
        <div className="text-xs text-slate-500">v1.0.0 Enterprise</div>
      </div>
    </div>
  );
}
