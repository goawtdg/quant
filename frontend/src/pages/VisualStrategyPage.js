import React, { useState } from 'react';
import { Card } from 'antd';
import VisualStrategyEditor from '../components/VisualStrategyEditor';

const VisualStrategyPage = () => {
  const [loading] = useState(false);
  
  return (
    <Card>
      <VisualStrategyEditor mode="view" />
    </Card>
  );
};

export default VisualStrategyPage; 