import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/layout/AppLayout";
import { Admin } from "./pages/Admin";
import { Auth } from "./pages/Auth";
import { Dashboard } from "./pages/Dashboard";
import { Diagnostic } from "./pages/Diagnostic";
import { DiagnosticResult } from "./pages/DiagnosticResult";
import { History } from "./pages/History";
import { Home } from "./pages/Home";
import { Onboarding } from "./pages/Onboarding";
import { Practice } from "./pages/Practice";
import { PracticeResult } from "./pages/PracticeResult";

export function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/auth" element={<Auth />} />
        <Route path="/onboarding" element={<Onboarding />} />
        <Route path="/diagnostic" element={<Diagnostic />} />
        <Route path="/diagnostic/result" element={<DiagnosticResult />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/practice/:planId" element={<Practice />} />
        <Route path="/practice/result" element={<PracticeResult />} />
        <Route path="/history" element={<History />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
