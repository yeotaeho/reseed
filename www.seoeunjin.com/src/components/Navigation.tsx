'use client';

import { Button } from '@/components/ui/button';
import { 
  Wind, 
  Leaf, 
  Droplet, 
  Brain, 
  Info,
  Sprout,
  User,
  LogOut,
  FileText,
  LayoutDashboard
} from 'lucide-react';
import { useRouter, usePathname } from 'next/navigation';
import { useUserStore } from '@/store/userStore';

export function Navigation() {
  const router = useRouter();
  const pathname = usePathname();
  const { user, logout } = useUserStore();

  const handleLogout = () => {
    logout();
    sessionStorage.removeItem('accessToken');
    sessionStorage.removeItem('user');
    router.push('/');
  };

  const dashboardTabs = [
    { id: 'about', label: 'About', path: '/about', icon: Info },
    { id: 'renewable', label: 'RE100', path: '/renewable-energy', icon: Wind },
    { id: 'hydrogen', label: 'Green H₂', path: '/green-hydrogen', icon: Droplet },
    { id: 'biochar', label: 'Biochar', path: '/biochar', icon: Leaf },
    { id: 'ai', label: 'AI 최적화', path: '/ai-optimization', icon: Brain },
  ];

  const otherTabs = [
    { id: 'mrv', label: '보고서(MRV)', path: '/mrv', icon: FileText },
  ];

  return (
    <aside className="fixed left-0 top-0 h-screen w-64 bg-sidebar border-r border-sidebar-border flex flex-col z-50">
      {/* Logo */}
      <div
        className="flex items-center space-x-3 px-6 py-6 cursor-pointer border-b border-sidebar-border"
        onClick={() => router.push('/')}
      >
        <Sprout className="h-8 w-8 text-sidebar-primary" />
        <h1 className="text-xl font-bold text-sidebar-foreground">
          RE:SEED
        </h1>
      </div>

      {/* Navigation Menu */}
      <nav className="flex-1 overflow-y-auto px-4 py-6">
        {/* DASHBOARD Section */}
        <div className="mb-8">
          <h2 className="text-xs font-semibold text-sidebar-foreground/60 uppercase tracking-wider px-3 mb-3">
            DASHBOARD
          </h2>
          <div className="space-y-1">
            {dashboardTabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = pathname === tab.path || pathname.startsWith(tab.path + '/');

              return (
                <button
                  key={tab.id}
                  onClick={() => router.push(tab.path)}
                  className={`
                    w-full flex items-center space-x-3 px-3 py-2.5 rounded-lg transition-all duration-200
                    ${isActive
                      ? 'bg-sidebar-primary text-sidebar-primary-foreground'
                      : 'text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
                    }
                  `}
                >
                  <Icon className="h-5 w-5" />
                  <span className="font-medium text-sm">{tab.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Other Section */}
        {otherTabs.length > 0 && (
          <div className="mb-8">
            <h2 className="text-xs font-semibold text-sidebar-foreground/60 uppercase tracking-wider px-3 mb-3">
              REPORTS
            </h2>
            <div className="space-y-1">
              {otherTabs.map((tab) => {
                const Icon = tab.icon;
                const isActive = pathname === tab.path || pathname.startsWith(tab.path + '/');

                return (
                  <button
                    key={tab.id}
                    onClick={() => router.push(tab.path)}
                    className={`
                      w-full flex items-center space-x-3 px-3 py-2.5 rounded-lg transition-all duration-200
                      ${isActive
                        ? 'bg-sidebar-primary text-sidebar-primary-foreground'
                        : 'text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
                      }
                    `}
                  >
                    <Icon className="h-5 w-5" />
                    <span className="font-medium text-sm">{tab.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </nav>

      {/* Bottom Section */}
      <div className="border-t border-sidebar-border px-4 py-4 space-y-2">
        {/* User Profile */}
        {user && (
          <div className="flex items-center space-x-3 px-3 py-2">
            <div className="h-10 w-10 rounded-full bg-sidebar-primary flex items-center justify-center">
              <User className="h-5 w-5 text-sidebar-primary-foreground" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-sidebar-foreground truncate">
                {user.name || user.email}
              </p>
              {user.id && (
                <p className="text-xs text-sidebar-foreground/60">
                  User ID: {user.id}
                </p>
              )}
            </div>
          </div>
        )}

        {/* Login/Logout */}
        {!user ? (
          <Button
            onClick={() => router.push('/login')}
            className="w-full bg-sidebar-primary text-sidebar-primary-foreground hover:bg-sidebar-primary/90"
          >
            <User className="h-4 w-4 mr-2" />
            로그인
          </Button>
        ) : (
          <Button
            variant="ghost"
            onClick={handleLogout}
            className="w-full text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-accent"
          >
            <LogOut className="h-4 w-4 mr-2" />
            로그아웃
          </Button>
        )}
      </div>
    </aside>
  );
}
