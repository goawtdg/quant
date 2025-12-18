import React, { useState } from 'react';
import { analyzeTable } from '../api/aiAnalysis';

export default function TableAnalysis() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState('');
  const [loading, setLoading] = useState(false);

  const handleFileChange = e => setFile(e.target.files[0]);

  const handleAnalyze = async () => {
    if (!file) return alert('请先选择CSV文件');
    setLoading(true);
    setResult('');
    try {
      const res = await analyzeTable(file);
      setResult(res.summary || '无结果');
    } catch (e) {
      setResult('分析失败，请重试');
    }
    setLoading(false);
  };

  return (
    <div>
      <h3>AI表格解读</h3>
      <input type="file" accept=".csv" onChange={handleFileChange} />
      <button onClick={handleAnalyze} disabled={loading}>
        {loading ? '分析中...' : '开始分析'}
      </button>
      <div style={{whiteSpace: 'pre-wrap', marginTop: 16}}>
        {result}
      </div>
    </div>
  );
} 