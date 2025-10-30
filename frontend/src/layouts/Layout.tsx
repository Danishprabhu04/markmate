import React from 'react';
import { GraduationCap, Sun, Moon, Eye, EyeOff, BookOpen, Zap, LogIn } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useEvaluationStore } from '@/store/evaluationStore';
import { Link, useLocation } from 'react-router-dom';

interface LayoutProps {
  children: React.ReactNode;
}

export const Layout: React.FC<LayoutProps> = ({ children }) => {
  const { viewMode, isDarkMode, toggleViewMode, toggleDarkMode } = useEvaluationStore();
  const location = useLocation();

  React.useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  const isActivePath = (path: string) => location.pathname === path;

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-primary/5 font-mono relative overflow-hidden">
      {/* Animated Background Elements */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-primary/10 to-secondary/5 rounded-full blur-3xl opacity-70 animate-pulse"></div>
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-gradient-to-br from-accent/10 to-primary/5 rounded-full blur-3xl opacity-50 animate-pulse animation-delay-1000"></div>
        <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-60 h-60 bg-gradient-to-br from-secondary/5 to-accent/10 rounded-full blur-2xl opacity-40 animate-pulse animation-delay-2000"></div>
      </div>

      {/* Top Navigation Bar */}
      <nav className="bg-card/80 backdrop-blur-xl border-b-2 border-primary/30 shadow-2xl relative z-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-8">
              <Link to="/" className="flex items-center space-x-3 group">
                <div className="relative">
                  <div className="w-10 h-10 bg-gradient-to-br from-primary via-primary to-primary/80 flex items-center justify-center transform rotate-3 group-hover:rotate-0 transition-transform duration-500 shadow-lg group-hover:shadow-primary/25">
                    <GraduationCap className="h-6 w-6 text-primary-foreground drop-shadow-sm" />
                  </div>
                  <div className="absolute -top-1 -right-1 w-3 h-3 bg-accent rounded-full animate-pulse shadow-sm"></div>
                  <div className="absolute -top-0 -right-0 w-2 h-2 bg-secondary rounded-full animate-ping opacity-75"></div>
                </div>
                <div className="hidden sm:block">
                  <h1 className="text-2xl font-bold bg-gradient-to-r from-foreground to-foreground/70 bg-clip-text text-transparent tracking-wide drop-shadow-sm">
                    MARKMATE
                  </h1>
                  <div className="flex items-center space-x-2">
                    <div className="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse"></div>
                    <p className="text-xs text-muted-foreground font-medium">
                      advanced ai-powered grading
                    </p>
                  </div>
                </div>
              </Link>

              <div className="hidden md:flex items-center space-x-1">
                <Link
                  to="/upload"
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    isActivePath('/upload')
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent/10'
                  }`}
                >
                  UPLOAD
                </Link>
                <Link
                  to="/extraction"
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    isActivePath('/extraction')
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent/10'
                  }`}
                >
                  ANALYZE
                </Link>
                <Link
                  to="/evaluation"
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    isActivePath('/evaluation')
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent/10'
                  }`}
                >
                  EVALUATE
                </Link>
                <Link
                  to="/results"
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    isActivePath('/results')
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent/10'
                  }`}
                >
                  RESULTS
                </Link>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              <Link to="/login">
                <Button
                  variant="outline"
                  size="sm"
                  className="text-muted-foreground hover:text-foreground border-primary/30 hover:border-primary/60"
                >
                  <LogIn className="h-4 w-4 mr-2" />
                  LOGIN
                </Button>
              </Link>
              <Button
                variant="ghost"
                size="sm"
                onClick={toggleViewMode}
                className="text-muted-foreground hover:text-foreground"
              >
                {viewMode === 'compare' ?
                  <><EyeOff className="h-4 w-4 mr-2" />HIDE</> :
                  <><Eye className="h-4 w-4 mr-2" />SHOW</>
                }
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={toggleDarkMode}
                className="text-muted-foreground hover:text-foreground"
              >
                {isDarkMode ?
                  <><Sun className="h-4 w-4 mr-2" />LIGHT</> :
                  <><Moon className="h-4 w-4 mr-2" />DARK</>
                }
              </Button>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content - global tight spacing */}
      <main className="flex-1 relative bg-background">
        {/* Background Pattern */}
        <div className="absolute inset-0 opacity-[0.015] dark:opacity-[0.03]">
          <div className="absolute inset-0" style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23000000' fill-opacity='0.05'%3E%3Ccircle cx='7' cy='7' r='2'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`,
          }} />
        </div>

        <div className="relative min-h-full">
          {children}
        </div>
      </main>

      {/* Footer - more minimal */}
      <footer className="bg-card border-t border-primary/20 mt-8">
      <div className="px-6 py-4">
        <div className="flex flex-col sm:flex-row justify-between items-center text-xs text-muted-foreground font-mono">
          <div>© 2024 MarkMate. Built with React & TypeScript.</div>
          <div className="mt-2 sm:mt-0">v2.0.1 • AI-powered PDF grading</div>
        </div>
      </div>
      </footer>
    </div>
  );
};
