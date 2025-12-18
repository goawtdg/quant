import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Layout } from 'antd';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import StrategyBuilder from './pages/StrategyBuilder';
import BacktestPage from './pages/BacktestPage';
import VisualStrategyPage from './pages/VisualStrategyPage';
import TutorialPage from './pages/TutorialPage';
import StockDataPage from './pages/StockDataPage';
import Navbar from './components/Navbar';
import PrivateRoute from './components/PrivateRoute';
import BacktestResults from './components/BacktestResults';
import AiAnalysis from './pages/AiAnalysis';

const { Content } = Layout;

function App() {
  return (
    <Router>
      <Layout style={{ minHeight: '100vh' }}>
        <Navbar />
        <Content style={{ padding: '0 50px', marginTop: 64 }}>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
            <Route path="/strategy-builder" element={<PrivateRoute><StrategyBuilder /></PrivateRoute>} />
            <Route path="/strategy-builder/:id" element={<PrivateRoute><StrategyBuilder /></PrivateRoute>} />
            <Route path="/visual-strategy" element={<PrivateRoute><VisualStrategyPage /></PrivateRoute>} />
            <Route path="/backtest/:id" element={<PrivateRoute><BacktestPage /></PrivateRoute>} />
            <Route path="/stock-data" element={<PrivateRoute><StockDataPage /></PrivateRoute>} />
            <Route path="/tutorials" element={<TutorialPage />} />
            <Route path="/backtest-results/:backtestId" element={<PrivateRoute><BacktestResultsWrapper /></PrivateRoute>} />
            <Route path="/ai-analysis" element={<PrivateRoute><AiAnalysis /></PrivateRoute>} />
          </Routes>
        </Content>
      </Layout>
    </Router>
  );
}

function BacktestResultsWrapper() {
  const { backtestId } = require('react-router-dom').useParams();
  return <BacktestResults backtestId={backtestId} />;
}

export default App; 