import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/layout/Layout';
import Dashboard from './pages/Dashboard';
import Documents from './pages/Documents';
import Extraction from './pages/Extraction';
import Preprocessing from './pages/Preprocessing';
import Chunking from './pages/Chunking';
import Metadata from './pages/Metadata';
import Indexing from './pages/Indexing';
import RetrievalLab from './pages/RetrievalLab';
import Chat from './pages/Chat';

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/documents" element={<Documents />} />
        <Route path="/extraction/:docId" element={<Extraction />} />
        <Route path="/preprocessing/:docId" element={<Preprocessing />} />
        <Route path="/chunking/:docId" element={<Chunking />} />
        <Route path="/metadata/:docId" element={<Metadata />} />
        <Route path="/indexing/:docId" element={<Indexing />} />
        <Route path="/retrieval" element={<RetrievalLab />} />
        <Route path="/chat" element={<Chat />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
