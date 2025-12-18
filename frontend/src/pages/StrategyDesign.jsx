import React, { useState } from 'react';
import { designStrategy } from '../api/aiAnalysis';

export default function StrategyDesign() {
  const [desc, setDesc] = useState('');
  const [result, setResult] = useState('');
  const [loading, setLoading] = useState(false);

  const handleDesign = async () => {
    if (!desc.trim()) return alert('请输入策略需求');
    setLoading(true);
    setResult('');
    try {
      const res = await designStrategy(desc);
      setResult(res.suggestion || '无结果');
    } catch (e) {
      setResult('生成失败，请重试');
    }
    setLoading(false);
  };

  return (
    <div>
      <h3>AI策略设计</h3>
      <textarea
        rows={4}
        style={{width: '100%'}}
        placeholder="请输入你的策略需求，如：我要做均线交叉策略"
        value={desc}
        onChange={e => setDesc(e.target.value)}
      />
      <button onClick={handleDesign} disabled={loading}>
        {loading ? '生成中...' : '生成策略'}
      </button>
      <div style={{whiteSpace: 'pre-wrap', marginTop: 16}}>
        {result}
      </div>
    </div>
  );
} 