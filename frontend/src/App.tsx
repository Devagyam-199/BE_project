import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
import { Dashboard } from './pages/Dashboard';
import { UploadInvoices } from './pages/UploadInvoices';
import { ReviewQueueList } from './pages/ReviewQueueList';
import { ReviewQueue } from './pages/ReviewQueue';
import { ExportData } from './pages/ExportData';

function App() {
  return (
    <Router>
      <MainLayout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/upload" element={<UploadInvoices />} />
          <Route path="/review" element={<ReviewQueueList />} />
          <Route path="/review/:invoiceId" element={<ReviewQueue />} />
          <Route path="/export" element={<ExportData />} />
        </Routes>
      </MainLayout>
    </Router>
  );
}

export default App;
