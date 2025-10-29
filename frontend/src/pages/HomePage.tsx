import React from 'react';
import { FileText, Upload, Cpu, BarChart3, Terminal, ChevronRight, Play, Sparkles, Zap, BookOpen, GraduationCap, Star, ArrowRight, Rocket } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Link } from 'react-router-dom';

export const HomePage: React.FC = () => {
  const [currentStep, setCurrentStep] = React.useState(0);
  const [animatedText, setAnimatedText] = React.useState('');
  const fullText = "Advanced AI-Powered PDF Grading Platform";
  const [currentIndex, setCurrentIndex] = React.useState(0);

  React.useEffect(() => {
    const timer = setTimeout(() => {
      if (currentIndex < fullText.length) {
        setAnimatedText(fullText.slice(0, currentIndex + 1));
        setCurrentIndex(currentIndex + 1);
      }
    }, 50);

    return () => clearTimeout(timer);
  }, [currentIndex, fullText]);

  const workflow = [
    {
      icon: Upload,
      title: "UPLOAD",
      description: "Drop your PDF files",
      code: "$ markmate upload student.pdf answer.pdf",
      gradient: "from-blue-500/20 to-purPle-500/20"
    },
    {
      icon: Cpu,
      title: "PROCESS",
      description: "AI extracts and analyzes",
      code: "⟳ Processing questions... [2/5]",
      gradient: "from-purple-500/20 to-pink-500/20"
    },
    {
      icon: FileText,
      title: "REVIEW",
      description: "Check extracted content",
      code: "> Questions: 5 | Matches: 95%",
      gradient: "from-pink-500/20 to-rose-500/20"
    },
    {
      icon: BarChart3,
      title: "RESULTS",
      description: "Get detailed scores",
      code: "✓ Evaluation complete! Grade: A-",
      gradient: "from-emerald-500/20 to-teal-500/20"
    }
  ];

  React.useEffect(() => {
    const interval = setInterval(() => {
      setCurrentStep((prev) => (prev + 1) % workflow.length);
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-6 py-8 space-y-16">
      {/* Animated Hero Section */}
      <div className="relative">
        {/* Background Effects */}
        <div className="absolute inset-0 -z-10 overflow-hidden">
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-gradient-to-r from-primary/20 to-secondary/20 rounded-full blur-3xl animate-pulse opacity-50"></div>
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-gradient-to-r from-accent/20 to-primary/20 rounded-full blur-3xl animate-pulse opacity-50 animation-delay-1000"></div>
        </div>

        {/* Hero Content */}
        <div className="text-center space-y-8 max-w-4xl mx-auto">
          {/* Main Heading */}
          <div className="space-y-6">
            <div className="space-y-2">
              <h1 className="text-6xl md:text-7xl font-bold bg-gradient-to-r from-foreground via-foreground to-foreground/70 bg-clip-text text-transparent tracking-tight">
                MARK<span className="bg-gradient-to-r from-primary via-purple-600 to-accent bg-clip-text text-transparent">MATE</span>
              </h1>
              <div className="flex items-center justify-center space-x-2 text-muted-foreground">
                <Sparkles className="h-5 w-5 text-primary animate-pulse" />
                <p className="text-lg font-medium">{animatedText}</p>
                <Zap className="h-5 w-5 text-accent animate-pulse" />
              </div>
            </div>

            <p className="text-xl text-muted-foreground max-w-2xl mx-auto leading-relaxed">
              Transform traditional grading with cutting-edge AI. Upload PDFs, extract content,
              and receive detailed evaluations in seconds. Precise, fast, and intelligent.
            </p>
          </div>

          {/* CTA Buttons
          <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
            <Link to="/upload">
              <Button size="lg" className="bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90 shadow-xl hover:shadow-2xl transition-all duration-300 transform hover:scale-105 font-mono px-8 py-4 text-lg group">
                <Rocket className="h-5 w-5 mr-2 group-hover:animate-bounce" />
                START GRADING NOW
                <ArrowRight className="h-5 w-5 ml-2 group-hover:translate-x-1 transition-transform duration-300" />
              </Button>
            </Link>
            <Button variant="outline" size="lg" className="border-2 border-primary/30 hover:bg-primary/10 shadow-lg font-mono px-6 py-4 group">
              <Play className="h-5 w-5 mr-2 text-primary group-hover:scale-110 transition-transform duration-300" />
              WATCH DEMO
            </Button>
          </div> */}

          {/* Social Proof */}
          <div className="flex items-center justify-center space-x-6 text-sm text-muted-foreground">
            <div className="flex items-center space-x-1">
              <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
              <span className="font-medium">95% Accuracy</span>
            </div>
            <div className="w-px h-4 bg-border"></div>
            <div className="flex items-center space-x-1">
              <GraduationCap className="h-4 w-4 text-primary" />
              <span>30+ Universities</span>
            </div>
            <div className="w-px h-4 bg-border"></div>
            <div className="flex items-center space-x-1">
              <Zap className="h-4 w-4 text-accent" />
              <span>30s Processing</span>
            </div>
          </div>
        </div>
      </div>

      {/* Workflow Animation */}
      <section className="space-y-8">
        <div className="text-center space-y-2">
          <h2 className="text-2xl font-bold font-mono">HOW IT WORKS</h2>
          <p className="text-muted-foreground font-mono text-sm">
            Four simple steps from PDF to grades
          </p>
        </div>

        <div className="grid md:grid-cols-4 gap-4">
          {workflow.map((step, index) => (
            <div key={step.title} className="relative">
              <Card className={`transition-all duration-500 ${
                index === currentStep
                  ? 'bg-primary/5 border-primary/50 shadow-lg'
                  : 'bg-card border-border hover:border-primary/30'
              }`}>
                <CardContent className="p-6 text-center space-y-4">
                  <div className={`w-12 h-12 mx-auto rounded-lg flex items-center justify-center transition-colors ${
                    index === currentStep ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'
                  }`}>
                    <step.icon className="h-6 w-6" />
                  </div>

                  <div>
                    <h3 className="font-bold font-mono text-sm mb-1">{step.title}</h3>
                    <p className="text-xs text-muted-foreground font-mono">{step.description}</p>
                  </div>

                  <div className={`text-xs font-mono p-2 rounded border transition-colors ${
                    index === currentStep
                      ? 'bg-primary/10 border-primary/30 text-primary'
                      : 'bg-muted/50 border-border text-muted-foreground'
                  }`}>
                    {step.code}
                  </div>
                </CardContent>
              </Card>

              {index < workflow.length - 1 && (
                <div className="hidden md:block absolute top-1/2 -right-2 transform -translate-y-1/2 w-4 h-0.5 bg-primary/30"></div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Stats/Features */}
      <section className="space-y-8">
        <div className="text-center space-y-2">
          <h2 className="text-2xl font-bold font-mono">TECHNICAL SPECS</h2>
          <p className="text-muted-foreground font-mono text-sm">
            Built for performance and accuracy
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          <Card className="bg-gradient-to-br from-primary/5 to-accent/5">
            <CardContent className="p-6 text-center space-y-2">
              <div className="text-3xl font-bold text-primary font-mono">95%</div>
              <div className="text-sm font-mono text-muted-foreground">AVERAGE ACCURACY</div>
              <div className="text-xs text-muted-foreground">AI-powered text matching</div>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-accent/5 to-primary/5">
            <CardContent className="p-6 text-center space-y-2">
              <div className="text-3xl font-bold text-accent font-mono">{`<30s`}</div>
              <div className="text-sm font-mono text-muted-foreground">PROCESSING TIME</div>
              <div className="text-xs text-muted-foreground">From upload to results</div>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-primary/5 to-secondary/5">
            <CardContent className="p-6 text-center space-y-2">
              <div className="text-3xl font-bold text-secondary font-mono">∞</div>
              <div className="text-sm font-mono text-muted-foreground">PDF SUPPORT</div>
              <div className="text-xs text-muted-foreground">Unlimited file sizes</div>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="text-center space-y-6 py-12">
        <div className="space-y-4">
          <h2 className="text-3xl font-bold font-mono">READY TO GRADE?</h2>
          <p className="text-muted-foreground font-mono max-w-md mx-auto">
            Upload your first set of papers and see the magic happen.
          </p>
        </div>

        <div className="flex justify-center">
          <Link to="/upload">
            <Button variant="outline" size="lg" className="font-mono px-8 py-4 space-x-2">
              <Terminal className="h-5 w-5" />
              <span>OPEN TERMINAL</span>
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
};
