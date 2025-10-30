import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Layout } from '@/layouts/Layout';
import { HomePage } from '@/pages/HomePage';
import { UploadPage } from '@/pages/UploadPage';
import { ExtractionPage } from '@/pages/ExtractionPage';
import { EvaluationPage } from '@/pages/EvaluationPage';
import { ResultsPage } from '@/pages/ResultsPage';
import { LoginPage } from '@/pages/LoginPage';
import { RegisterPage } from '@/pages/RegisterPage';
import { Toaster } from '@/components/ui/toaster';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/*" element={
          <Layout>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/upload" element={<UploadPage />} />
              <Route path="/extraction" element={<ExtractionPage />} />
              <Route path="/evaluation" element={<EvaluationPage />} />
              <Route path="/results" element={<ResultsPage />} />
            </Routes>
          </Layout>
        } />
      </Routes>
      <Toaster />
    </Router>
  );
}

export default App;
